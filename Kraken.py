import asyncio
import urllib.request
import json
import pyautogui
import pygetwindow as gw
from lcu_driver import Connector
import time
import threading
import customtkinter as ctk
import os
from pathlib import Path

try:
    ver_url = "https://ddragon.leagueoflegends.com/api/versions.json"
    latest_version = json.loads(urllib.request.urlopen(ver_url).read().decode())[0]
    champ_data = json.loads(urllib.request.urlopen(f"https://ddragon.leagueoflegends.com/cdn/{latest_version}/data/en_US/champion.json").read().decode())['data']
    
    CHAMP_NAME_TO_ID = {}
    CHAMP_NAMES_DISPLAY = ["Bravery"]
    for name, info in champ_data.items():
        clean = info['name'].lower().replace(" ", "").replace("'", "").replace(".", "")
        CHAMP_NAME_TO_ID[clean] = int(info['key'])
        CHAMP_NAMES_DISPLAY.append(info['name'])
    CHAMP_NAMES_DISPLAY.sort()
    db_status = "Database loaded!"
except: 
    db_status = "Error loading DB"

ROLES = ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY")
CONFIG_PATH = Path(os.getenv("APPDATA") or Path.home()) / "Kraken" / "config.json"

def load_autofill_config():
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    autofill = data.get("autofill", {})
    if not isinstance(autofill, dict):
        return {}
    return {
        role: val.strip()
        for role, val in autofill.items()
        if role in ROLES and isinstance(val, str)
    }

def save_autofill_config(role_entries):
    try:
        data = {}
        if CONFIG_PATH.exists():
            try:
                existing = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                if isinstance(existing, dict):
                    data = existing
            except (OSError, json.JSONDecodeError):
                pass
        data["autofill"] = {
            role: entry.get().strip()
            for role, entry in role_entries.items()
        }
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError as e:
        print(f"[WARNING] Beállítások mentése sikertelen: {e}")

PICK_PRIORITIES = []
ROLE_PICK_PRIORITIES = {r: [] for r in ROLES}
PREFERRED_POSITIONS = set()
BAN_CHAMPION_ID = None
EXECUTED_LOCK_ACTIONS = set()
APPEAR_OFFLINE = False
AUTO_RUNES = False
AUTO_SPELLS = False
BOT_RUNNING = False
LOCK_TASK = None
LOCK_TARGET_CHAMP = None
LOCK_TARGET_CONFIRMED = False
LAST_LOCK_ACTION_ID = None
LAST_LOCK_POSITION = None

connector = Connector()
app_connection = None
app_loop = None
app_instance = None

def parse_champ_id(text):
    raw = text.strip().lower()
    if not raw:
        return None
    if raw == 'bravery':
        return 0
    clean = raw.replace(" ", "").replace("'", "").replace(".", "")
    return CHAMP_NAME_TO_ID.get(clean, -1)

def update_preferred_positions(lobby_data):
    global PREFERRED_POSITIONS
    if not isinstance(lobby_data, dict):
        return
    local_member = lobby_data.get('localMember') or {}
    first_pos = (local_member.get('firstPositionPreference') or '').upper()
    second_pos = (local_member.get('secondPositionPreference') or '').upper()
    new_prefs = {p for p in (first_pos, second_pos) if p in ROLES}
    if new_prefs != PREFERRED_POSITIONS:
        PREFERRED_POSITIONS = new_prefs
        print(f"[INFO] Kiválasztott role-ok frissítve: {sorted(PREFERRED_POSITIONS)}")

async def fetch_lobby_preferences(connection):
    try:
        res = await connection.request('get', '/lol-lobby/v2/lobby')
        if res.status == 200:
            data = await res.json()
            update_preferred_positions(data)
    except Exception as e:
        print(f"[WARNING] Lobby role-ok lekérése sikertelen: {e}")

def get_local_position(session, local_cell_id):
    for player in session.get('myTeam', []):
        if player.get('cellId') == local_cell_id:
            pos = (player.get('assignedPosition') or '').upper()
            return pos if pos in ROLES else "UNSELECTED"
    return "UNSELECTED"

def get_active_pick_priorities(position):
    pos_key = (position or "").upper()
    if pos_key in PREFERRED_POSITIONS:
        return PICK_PRIORITIES
    role_list = ROLE_PICK_PRIORITIES.get(pos_key) or []
    if role_list:
        return role_list
    return PICK_PRIORITIES

def stop_lock_task(from_gui=False):
    global LOCK_TASK, LOCK_TARGET_CHAMP, LOCK_TARGET_CONFIRMED
    LOCK_TARGET_CHAMP = None
    LOCK_TARGET_CONFIRMED = False
    task = LOCK_TASK
    LOCK_TASK = None
    if task and not task.done():
        try:
            if from_gui and app_loop and app_loop.is_running():
                app_loop.call_soon_threadsafe(task.cancel)
            else:
                task.cancel()
        except RuntimeError:
            pass

def click_bravery_button():
    if not BOT_RUNNING:
        return
    lol_windows = gw.getWindowsWithTitle('League of Legends')
    if not lol_windows:
        print("[ERROR] League of Legends window not found!")
        return
    lol_win = lol_windows[0]
    lol_win.activate()
    time.sleep(0.1)
    if not BOT_RUNNING:
        return
    original_x, original_y = pyautogui.position()
    bravery_x = lol_win.left + int(lol_win.width * 0.294)
    bravery_y = lol_win.top + int(lol_win.height * 0.235)
    lock_x = lol_win.left + int(lol_win.width * 0.50)
    lock_y = lol_win.top + int(lol_win.height * 0.85)
    pyautogui.click(bravery_x, bravery_y)
    print("[MACRO] Clicked on Bravery!")
    time.sleep(0.1)
    if not BOT_RUNNING:
        pyautogui.moveTo(original_x, original_y)
        return
    pyautogui.click(lock_x, lock_y)
    print("[MACRO] Clicked on Lock-in button!")
    pyautogui.moveTo(original_x, original_y)

async def get_action_by_id(connection, action_id):
    res = await connection.request('get', '/lol-champ-select/v1/session')
    if res.status != 200:
        return None
    session = await res.json()
    for group in session.get('actions', []):
        for act in group:
            if act.get('id') == action_id:
                return act
    return None

async def lock_in_champion(connection, action_id, champion_id):
    before = await get_action_by_id(connection, action_id)
    print(f"[DEBUG] Lock-in előtt (id={action_id}): {before}")
    if before is None:
        print(f"[ERROR] Nem található az action (id={action_id}) a sessionben.")
        return False
    if before.get('completed'):
        return True
    if not before.get('isInProgress'):
        print(f"[WARNING] Az action (id={action_id}) nincs folyamatban (isInProgress=False).")

    if before.get('championId') != champion_id:
        hover_res = await connection.request(
            'patch',
            f"/lol-champ-select/v1/session/actions/{action_id}",
            json={'championId': champion_id},
        )
        print(f"[DEBUG] Pre-lock hover PATCH -> status={hover_res.status}")
        await asyncio.sleep(0.15)

    res = await connection.request(
        'patch',
        f"/lol-champ-select/v1/session/actions/{action_id}",
        json={'championId': champion_id, 'completed': True},
    )
    err = '' if res.status in (200, 204) else await res.text()
    print(f"[DEBUG] Lock-in PATCH -> status={res.status} {err}".rstrip())
    await asyncio.sleep(0.4)
    after = await get_action_by_id(connection, action_id)
    if after and after.get('completed'):
        print(f"[SUCCESS] Lock-in megerősítve (PATCH): champ={after.get('championId')}")
        return True

    print(f"[WARNING] PATCH után sem completed: {after} | POST /complete próba...")
    res2 = await connection.request('post', f"/lol-champ-select/v1/session/actions/{action_id}/complete")
    err2 = '' if res2.status in (200, 204) else await res2.text()
    print(f"[DEBUG] Lock-in POST /complete -> status={res2.status} {err2}".rstrip())
    await asyncio.sleep(0.4)
    after2 = await get_action_by_id(connection, action_id)
    if after2 and after2.get('completed'):
        print(f"[SUCCESS] Lock-in megerősítve (POST /complete): champ={after2.get('championId')}")
        return True

    print(f"[ERROR] Lock-in sikertelen, állapot: {after2}")
    return False

async def apply_recommended_setup(connection, champion_id, position, apply_runes, apply_spells):
    try:
        print(f"[INFO] Ajánlott oldal keresése a hősnek ({champion_id}), pozíció: {position}...")
        
        res = await connection.request('get', f'/lol-perks/v1/recommended-pages/champion/{champion_id}/position/{position}/map/11')
        if res.status != 200:
            res = await connection.request('get', f'/lol-perks/v1/recommended-pages/champion/{champion_id}/position/UNSELECTED/map/11')
            
        recommended_pages = await res.json()
        if not recommended_pages:
            print("[INFO] Auto-Setup: Nem találtam beépített ajánlott oldalt ehhez a hőshöz.")
            return
            
        first_page = recommended_pages[0]

        if apply_spells:
            spell_ids = first_page.get('summonerSpellIds') or []
            if len(spell_ids) >= 2 and spell_ids[0] != spell_ids[1]:
                payload = {'spell1Id': int(spell_ids[0]), 'spell2Id': int(spell_ids[1])}
                spell_res = await connection.request('patch', '/lol-champ-select/v1/session/my-selection', json=payload)
                if spell_res.status in (200, 204):
                    print(f"[SUCCESS] Auto-Spells: D={payload['spell1Id']}, F={payload['spell2Id']}")
                else:
                    print(f"[ERROR] Auto-Spells sikertelen ({spell_res.status})")
            else:
                print(f"[WARNING] Auto-Spells: Érvénytelen ajánlott spell lista: {spell_ids}")

        if not apply_runes:
            return
        
        pages_res = await connection.request('get', '/lol-perks/v1/pages')
        pages = await pages_res.json()
        editable_pages = [p for p in pages if p.get('isEditable')]
        
        if editable_pages:
            await connection.request('delete', f"/lol-perks/v1/pages/{editable_pages[0]['id']}")
        else:
            print("[WARNING] Nincs szerkeszthető rúnaoldalad!")
            return
            
        raw_perks = first_page.get('perks') or first_page.get('selectedPerkIds') or []
        perks = []
        for p in raw_perks:
            if isinstance(p, dict):
                perk_id = p.get('id') or p.get('perkId') or p.get('perk')
                if perk_id: perks.append(int(perk_id))
            else:
                perks.append(int(p))
                
        p_style = first_page.get('primaryPerkStyleId') or first_page.get('primaryStyleId') or first_page.get('primaryStyle')
        s_style = first_page.get('secondaryPerkStyleId') or first_page.get('subStyleId') or first_page.get('subStyle')
        
        if (not p_style or not s_style) and perks:
            keystone_map = {
                8005: 8000, 8008: 8000, 8021: 8000, 8010: 8000,
                8112: 8100, 8124: 8100, 8128: 8100, 9923: 8100,
                8214: 8200, 8229: 8200, 8230: 8200,
                8437: 8400, 8439: 8400, 8465: 8400,
                8351: 8300, 8360: 8300, 8369: 8300
            }
            if not p_style: p_style = keystone_map.get(perks[0], 8000)
            if not s_style and len(perks) > 4:
                p4 = perks[4]
                if p4 == 8299: s_style = 8000
                elif p4 == 8410: s_style = 8300
                elif p4 == 8242: s_style = 8400
                elif str(p4).startswith('80') or str(p4).startswith('91'): s_style = 8000
                elif str(p4).startswith('81') or str(p4).startswith('99'): s_style = 8100
                elif str(p4).startswith('82'): s_style = 8200
                elif str(p4).startswith('83'): s_style = 8300
                elif str(p4).startswith('84'): s_style = 8400
                else: s_style = 8100

        new_page = {
            'name': 'Kraken Auto Rune',
            'primaryStyleId': p_style if p_style else 8000,
            'subStyleId': s_style if s_style else 8100,
            'selectedPerkIds': perks,
            'current': True
        }
        
        create_res = await connection.request('post', '/lol-perks/v1/pages', json=new_page)
        if create_res.status in (200, 201):
            print(f"[SUCCESS] Auto-Rune: Új oldal létrehozva!")
            
    except Exception as e:
        print(f"[ERROR] Auto-Setup végzetes hiba: {e}")

@connector.ready
async def connect(connection):
    global app_connection, app_loop
    app_connection = connection
    app_loop = asyncio.get_running_loop()
    print("\n[INFO] Successfully connected to League Client!")
    
    if APPEAR_OFFLINE:
        await connection.request('put', '/lol-chat/v1/me', json={'availability': 'offline'})
    await fetch_lobby_preferences(connection)

@connector.ws.register('/lol-lobby/v2/lobby', event_types=('CREATE', 'UPDATE'))
async def lobby_changed(connection, event):
    update_preferred_positions(event.data)

@connector.ws.register('/lol-matchmaking/v1/ready-check', event_types=('UPDATE',))
async def ready_check_changed(connection, event):
    if not BOT_RUNNING: return
    ready_check_state = event.data
    if ready_check_state and ready_check_state.get('state') == 'InProgress':
        if ready_check_state.get('playerResponse') == 'None':
            print("[MATCH] Meccs találva! Elfogadás...")
            await connection.request('post', '/lol-matchmaking/v1/ready-check/accept')

@connector.ws.register('/lol-gameflow/v1/gameflow-phase', event_types=('UPDATE',))
async def gameflow_changed(connection, event):
    global EXECUTED_LOCK_ACTIONS, LAST_LOCK_ACTION_ID, LAST_LOCK_POSITION
    if event.data != 'ChampSelect':
        EXECUTED_LOCK_ACTIONS.clear()
        LAST_LOCK_ACTION_ID = None
        LAST_LOCK_POSITION = None
        stop_lock_task(from_gui=False)

@connector.ws.register('/lol-champ-select/v1/session', event_types=('UPDATE',))
async def champ_select_changed(connection, event):
    global EXECUTED_LOCK_ACTIONS, BOT_RUNNING, LOCK_TASK, LOCK_TARGET_CHAMP, LOCK_TARGET_CONFIRMED, LAST_LOCK_ACTION_ID, LAST_LOCK_POSITION
    if not BOT_RUNNING: return
    session = event.data
    local_cell_id = session.get('localPlayerCellId')
    pos = get_local_position(session, local_cell_id)
    
    banned = []
    if 'bans' in session:
        banned = session['bans'].get('myTeamBans', []) + session['bans'].get('theirTeamBans', [])
    
    all_picks = []
    for action_group in session.get('actions', []):
        for action in action_group:
            if action.get('completed') and action.get('championId', 0) != 0:
                all_picks.append(action['championId'])

    # Ban előtti intent hover (diagnosztikával)
    active_for_intent = get_active_pick_priorities(pos)
    intent_key = f"INTENT_{pos}"
    if active_for_intent and intent_key not in EXECUTED_LOCK_ACTIONS:
        intent_target = next(
            (cid for cid in active_for_intent if cid > 0 and cid not in banned and cid not in all_picks),
            None
        )
        if intent_target is not None:
            EXECUTED_LOCK_ACTIONS.add(intent_key)
            for payload in (
                {'championId': intent_target},
                {'intentChampionId': intent_target},
            ):
                res = await connection.request(
                    'patch',
                    '/lol-champ-select/v1/session/my-selection',
                    json=payload,
                )
                print(f"[DEBUG] Intent {payload} -> status={res.status}")
                if res.status in (200, 204):
                    break

    for action_group in session.get('actions', []):
        for action in action_group:
            if action['actorCellId'] == local_cell_id:
                action_id = action['id']
                
                if action['type'] == 'pick' and action['completed']:
                    prev_target = LOCK_TARGET_CHAMP
                    stop_lock_task(from_gui=False)
                    if prev_target is not None and action.get('championId') != prev_target:
                        BOT_RUNNING = False
                        print("[INFO] Kézi véglegesítés észlelve, bot leállítva.")
                        if app_instance is not None:
                            app_instance.after(0, app_instance.stop_bot)
                        return
                    do_runes = AUTO_RUNES and "RUNES_SET" not in EXECUTED_LOCK_ACTIONS
                    do_spells = AUTO_SPELLS and "SPELLS_SET" not in EXECUTED_LOCK_ACTIONS
                    if do_runes or do_spells:
                        if do_runes:
                            EXECUTED_LOCK_ACTIONS.add("RUNES_SET")
                        if do_spells:
                            EXECUTED_LOCK_ACTIONS.add("SPELLS_SET")
                        asyncio.create_task(apply_recommended_setup(connection, action['championId'], pos, do_runes, do_spells))
                        
                elif not action['completed']:
                    if action['type'] == 'ban' and BAN_CHAMPION_ID is not None and action['championId'] != BAN_CHAMPION_ID:
                        await connection.request('patch', f"/lol-champ-select/v1/session/actions/{action_id}", json={'championId': BAN_CHAMPION_ID})
                        await connection.request('post', f"/lol-champ-select/v1/session/actions/{action_id}/complete")
                    
                    elif action['type'] == 'pick':
                        active_priorities = get_active_pick_priorities(pos)
                        if not active_priorities:
                            continue
                        if not action.get('isInProgress', False):
                            continue

                        if action_id in EXECUTED_LOCK_ACTIONS:
                            if LAST_LOCK_ACTION_ID == action_id and LAST_LOCK_POSITION != pos:
                                print(f"[INFO] Pozícióváltás ({LAST_LOCK_POSITION} -> {pos}), pick újraszámolása...")
                                EXECUTED_LOCK_ACTIONS.discard(action_id)
                                stop_lock_task(from_gui=False)
                            else:
                                cur_champ = action.get('championId', 0)
                                if LOCK_TARGET_CHAMP is not None:
                                    if cur_champ == LOCK_TARGET_CHAMP:
                                        LOCK_TARGET_CONFIRMED = True
                                    elif LOCK_TARGET_CONFIRMED and cur_champ != LOCK_TARGET_CHAMP:
                                        BOT_RUNNING = False
                                        stop_lock_task(from_gui=False)
                                        print("[INFO] Kézi hősválasztás észlelve, lock-in és bot leállítva.")
                                        if app_instance is not None:
                                            app_instance.after(0, app_instance.stop_bot)
                                continue
                        
                        target = None
                        for cid in active_priorities:
                            if cid == 0 or (cid not in banned and cid not in all_picks):
                                target = cid
                                break
                        
                        if target is None:
                            return

                        EXECUTED_LOCK_ACTIONS.add(action_id)
                        LAST_LOCK_ACTION_ID = action_id
                        LAST_LOCK_POSITION = pos
                        LOCK_TARGET_CHAMP = target
                        LOCK_TARGET_CONFIRMED = (action['championId'] == target)

                        if action['championId'] != target:
                            await connection.request('patch', f"/lol-champ-select/v1/session/actions/{action_id}", json={'championId': target})
                        
                        if not BOT_RUNNING:
                            return

                        timer = session.get('timer', {})
                        time_left_ms = timer.get('adjustedTimeLeftInPhase', 0)
                        time_left_sec = time_left_ms / 1000
                        wait_time = max(0, time_left_sec - 10)
                        print(f"[TIMER] pos={pos} | phase={timer.get('phase')} | adj={time_left_ms} ms | total={timer.get('totalTimeInPhase')} ms | wait={wait_time:.2f} s")

                        async def run_lock(conn, wait_s, tgt, act_id):
                            try:
                                if wait_s > 0:
                                    await asyncio.sleep(wait_s)
                                if not BOT_RUNNING:
                                    return
                                if tgt == 0:
                                    loop = asyncio.get_running_loop()
                                    await loop.run_in_executor(None, click_bravery_button)
                                else:
                                    await lock_in_champion(conn, act_id, tgt)
                            except asyncio.CancelledError:
                                print("[INFO] Lock-in megszakítva.")
                            except Exception as e:
                                print(f"[ERROR] Lock-in hiba: {e}")

                        LOCK_TASK = asyncio.create_task(run_lock(connection, wait_time, target, action_id))
                        return

class AutoQueueApp(ctk.CTk):
    def __init__(self):
        global app_instance
        super().__init__()
        app_instance = self
        self.title("Kraken")
        self.geometry("420x610")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        ctk.set_appearance_mode("dark")
        
        ctk.CTkLabel(self, text="Kraken LoL AutoQueue Client", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(16, 8))
        
        self.tabs = ctk.CTkTabview(self, width=380, height=450)
        self.tabs.pack(padx=16, pady=4)
        main_tab = self.tabs.add("Main")
        autofill_tab = self.tabs.add("Autofill")
        
        self.pick_entries = []
        for i in range(4):
            e = ctk.CTkEntry(main_tab, placeholder_text=f"Pick Option {i+1}", width=250)
            e.pack(pady=4)
            e.bind('<KeyRelease>', lambda ev, e=e: self.autocomplete(ev, e))
            self.pick_entries.append(e)
            
        self.ban_entry = ctk.CTkEntry(main_tab, placeholder_text="Ban Champion", width=250, border_color="#c42b2b")
        self.ban_entry.pack(pady=(14, 8))
        self.ban_entry.bind('<KeyRelease>', lambda ev, e=self.ban_entry: self.autocomplete(ev, e))
        
        self.offline_checkbox = ctk.CTkCheckBox(main_tab, text="Appear Offline", command=self.toggle_offline)
        self.offline_checkbox.pack(pady=4)
        
        auto_f = ctk.CTkFrame(main_tab, fg_color="transparent")
        auto_f.pack(pady=4)
        self.autorune_checkbox = ctk.CTkCheckBox(auto_f, text="Auto Runes", command=self.toggle_autorunes)
        self.autorune_checkbox.pack(side="left", padx=10)
        self.autospells_checkbox = ctk.CTkCheckBox(auto_f, text="Auto Spells", command=self.toggle_autospells)
        self.autospells_checkbox.pack(side="left", padx=10)
        
        ctk.CTkLabel(autofill_tab, text="Ignored if assigned role matches lobby choice", font=ctk.CTkFont(size=12), text_color="gray").pack(pady=(4, 10))
        self.role_entries = {}
        role_labels = {
            "TOP": "Top",
            "JUNGLE": "Jungle",
            "MIDDLE": "Mid",
            "BOTTOM": "ADC",
            "UTILITY": "Support",
        }
        for role in ROLES:
            row = ctk.CTkFrame(autofill_tab, fg_color="transparent")
            row.pack(pady=6, fill="x", padx=10)
            ctk.CTkLabel(row, text=role_labels[role], width=75, anchor="w").pack(side="left")
            e = ctk.CTkEntry(row, placeholder_text=f"{role_labels[role]} fallback (or Bravery)", width=240)
            e.pack(side="left", padx=(6, 0))
            e.bind('<KeyRelease>', lambda ev, e=e: self.autocomplete(ev, e))
            self.role_entries[role] = e
        for role, value in load_autofill_config().items():
            if value:
                self.role_entries[role].insert(0, value)
        
        btn_f = ctk.CTkFrame(self, fg_color="transparent")
        btn_f.pack(pady=8)
        self.start_btn = ctk.CTkButton(btn_f, text="Start", command=self.start_bot, fg_color="#1d8f3e", width=120)
        self.start_btn.pack(side="left", padx=10)
        self.cancel_btn = ctk.CTkButton(btn_f, text="Cancel", command=self.stop_bot, fg_color="#c42b2b", state="disabled", width=120)
        self.cancel_btn.pack(side="right", padx=10)
        
        ctk.CTkLabel(self, text="Made by Danka Ábel\nBubekotty#EUNE", font=ctk.CTkFont(size=11), text_color="gray").pack(side="bottom", pady=8)

        threading.Thread(target=connector.start, daemon=True).start()

    def autocomplete(self, event, entry):
        if event.keysym in ('BackSpace', 'Delete', 'Tab'): return
        typed = entry.get()
        if len(typed) < 2: return
        match = next((n for n in CHAMP_NAMES_DISPLAY if n.lower().startswith(typed.lower())), None)
        if match and match.lower() != typed.lower():
            entry.delete(0, 'end'); entry.insert(0, match); entry.select_range(len(typed), 'end')

    def toggle_offline(self):
        global APPEAR_OFFLINE
        APPEAR_OFFLINE = self.offline_checkbox.get()
        if app_connection and app_loop:
            status = 'offline' if APPEAR_OFFLINE else 'chat'
            asyncio.run_coroutine_threadsafe(
                app_connection.request('put', '/lol-chat/v1/me', json={'availability': status}),
                app_loop
            )
            
    def toggle_autorunes(self):
        global AUTO_RUNES
        AUTO_RUNES = self.autorune_checkbox.get()

    def toggle_autospells(self):
        global AUTO_SPELLS
        AUTO_SPELLS = self.autospells_checkbox.get()

    def _set_entries_state(self, state):
        for entry in self.pick_entries:
            entry.configure(state=state)
        for entry in self.role_entries.values():
            entry.configure(state=state)
        self.ban_entry.configure(state=state)

    def start_bot(self):
        global PICK_PRIORITIES, ROLE_PICK_PRIORITIES, BAN_CHAMPION_ID, APPEAR_OFFLINE, AUTO_RUNES, AUTO_SPELLS, BOT_RUNNING, EXECUTED_LOCK_ACTIONS, LAST_LOCK_ACTION_ID, LAST_LOCK_POSITION
        stop_lock_task(from_gui=True)
        EXECUTED_LOCK_ACTIONS.clear()
        LAST_LOCK_ACTION_ID = None
        LAST_LOCK_POSITION = None
        PICK_PRIORITIES = [
            cid for e in self.pick_entries
            if (cid := parse_champ_id(e.get())) is not None
        ]
        ROLE_PICK_PRIORITIES = {
            role: ([cid] if (cid := parse_champ_id(entry.get())) is not None else [])
            for role, entry in self.role_entries.items()
        }
        ban_cid = parse_champ_id(self.ban_entry.get())
        BAN_CHAMPION_ID = ban_cid if (ban_cid is not None and ban_cid > 0) else None
        APPEAR_OFFLINE = self.offline_checkbox.get()
        AUTO_RUNES = self.autorune_checkbox.get()
        AUTO_SPELLS = self.autospells_checkbox.get()
        BOT_RUNNING = True
        if app_connection and app_loop:
            asyncio.run_coroutine_threadsafe(fetch_lobby_preferences(app_connection), app_loop)
        
        save_autofill_config(self.role_entries)
        self._set_entries_state("disabled")
        self.start_btn.configure(state="disabled", text="Running...")
        self.cancel_btn.configure(state="normal")

    def stop_bot(self):
        global BOT_RUNNING
        BOT_RUNNING = False
        stop_lock_task(from_gui=True)
        if not self.winfo_exists():
            return
        
        self._set_entries_state("normal")
        self.start_btn.configure(state="normal", text="Start")
        self.cancel_btn.configure(state="disabled")

    def on_closing(self):
        global app_instance
        self.stop_bot()
        save_autofill_config(self.role_entries)
        app_instance = None
        self.destroy()

if __name__ == "__main__":
    AutoQueueApp().mainloop()