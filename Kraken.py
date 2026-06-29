import asyncio
import urllib.request
import json
import pyautogui
import pygetwindow as gw
from lcu_driver import Connector
import time
import threading
import customtkinter as ctk

# Adatbázis betöltése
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

# Globális változók
PICK_PRIORITIES = []
BAN_CHAMPION_ID = None
EXECUTED_LOCK_ACTIONS = set()
APPEAR_OFFLINE = False
AUTO_RUNES = False
BOT_RUNNING = False

connector = Connector()
app_connection = None
app_loop = None

def click_bravery_button():
    lol_windows = gw.getWindowsWithTitle('League of Legends')
    if not lol_windows:
        print("[ERROR] League of Legends window not found!")
        return
    lol_win = lol_windows[0]
    lol_win.activate()
    time.sleep(0.1)
    original_x, original_y = pyautogui.position()
    bravery_x = lol_win.left + int(lol_win.width * 0.294)
    bravery_y = lol_win.top + int(lol_win.height * 0.235)
    lock_x = lol_win.left + int(lol_win.width * 0.50)
    lock_y = lol_win.top + int(lol_win.height * 0.85)
    pyautogui.click(bravery_x, bravery_y)
    print("[MACRO] Clicked on Bravery!")
    time.sleep(0.1)
    pyautogui.click(lock_x, lock_y)
    print("[MACRO] Clicked on Lock-in button!")
    pyautogui.moveTo(original_x, original_y)

def click_lock_in_button():
    lol_windows = gw.getWindowsWithTitle('League of Legends')
    if not lol_windows:
        return
    lol_win = lol_windows[0]
    lol_win.activate()
    original_x, original_y = pyautogui.position()
    button_x = lol_win.left + int(lol_win.width * 0.50)
    button_y = lol_win.top + int(lol_win.height * 0.85)
    pyautogui.click(button_x, button_y)
    pyautogui.moveTo(original_x, original_y)
    print("[SUCCESS] Lock-in button clicked!")

async def set_first_recommended_rune(connection, champion_id, position):
    try:
        print(f"[INFO] Rúnák keresése a hősnek ({champion_id}), pozíció: {position}...")
        
        # Ajánlott rúnák lekérése
        res = await connection.request('get', f'/lol-perks/v1/recommended-pages/champion/{champion_id}/position/{position}/map/11')
        if res.status != 200:
            res = await connection.request('get', f'/lol-perks/v1/recommended-pages/champion/{champion_id}/position/UNSELECTED/map/11')
            
        recommended_pages = await res.json()
        if not recommended_pages:
            print("[INFO] Auto-Rune: Nem találtam beépített ajánlott rúnát ehhez a hőshöz.")
            return
            
        first_page = recommended_pages[0]
        
        # Rúnaoldalak lekérése
        pages_res = await connection.request('get', '/lol-perks/v1/pages')
        pages = await pages_res.json()
        editable_pages = [p for p in pages if p.get('isEditable')]
        
        if editable_pages:
            await connection.request('delete', f"/lol-perks/v1/pages/{editable_pages[0]['id']}")
        else:
            print("[WARNING] Nincs szerkeszthető rúnaoldalad!")
            return
            
        # Rúnák adatainak kinyerése (dict-ek kibontása!)
        raw_perks = first_page.get('perks') or first_page.get('selectedPerkIds') or []
        perks = []
        for p in raw_perks:
            if isinstance(p, dict):
                perk_id = p.get('id') or p.get('perkId') or p.get('perk')
                if perk_id: perks.append(int(perk_id))
            else:
                perks.append(int(p))
                
        p_style = first_page.get('primaryStyleId') or first_page.get('primaryStyle')
        s_style = first_page.get('subStyleId') or first_page.get('subStyle')
        
        # Stílusok meghatározása, ha hiányoznának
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
        print(f"[ERROR] Auto-Rune végzetes hiba: {e}")

@connector.ready
async def connect(connection):
    global app_connection, app_loop
    app_connection = connection
    app_loop = asyncio.get_running_loop()
    print("\n[INFO] Successfully connected to League Client!")
    
    if APPEAR_OFFLINE:
        await connection.request('put', '/lol-chat/v1/me', json={'availability': 'offline'})

# --- ÚJ: MECCS ELFOGADÁSA (READY CHECK) ---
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
    global EXECUTED_LOCK_ACTIONS
    if event.data != 'ChampSelect':
        EXECUTED_LOCK_ACTIONS.clear()

@connector.ws.register('/lol-champ-select/v1/session', event_types=('UPDATE',))
async def champ_select_changed(connection, event):
    if not BOT_RUNNING: return
    global EXECUTED_LOCK_ACTIONS
    session = event.data
    local_cell_id = session.get('localPlayerCellId')
    
    banned = []
    if 'bans' in session:
        banned = session['bans'].get('myTeamBans', []) + session['bans'].get('theirTeamBans', [])
    
    all_picks = []
    for action_group in session.get('actions', []):
        for action in action_group:
            if action.get('completed') and action.get('championId', 0) != 0:
                all_picks.append(action['championId'])

    for action_group in session.get('actions', []):
        for action in action_group:
            if action['actorCellId'] == local_cell_id:
                action_id = action['id']
                
                if action['type'] == 'pick' and action['completed']:
                    if AUTO_RUNES and "RUNES_SET" not in EXECUTED_LOCK_ACTIONS:
                        EXECUTED_LOCK_ACTIONS.add("RUNES_SET")
                        pos = "UNSELECTED"
                        for player in session.get('myTeam', []):
                            if player['cellId'] == local_cell_id:
                                pos = player.get('assignedPosition', '')
                                if not pos: pos = "UNSELECTED"
                                break
                        asyncio.create_task(set_first_recommended_rune(connection, action['championId'], pos))
                        
                elif not action['completed']:
                    if action['type'] == 'ban' and BAN_CHAMPION_ID is not None and action['championId'] != BAN_CHAMPION_ID:
                        await connection.request('patch', f"/lol-champ-select/v1/session/actions/{action_id}", json={'championId': BAN_CHAMPION_ID})
                        await connection.request('post', f"/lol-champ-select/v1/session/actions/{action_id}/complete")
                    
                    elif action['type'] == 'pick' and PICK_PRIORITIES:
                        if action_id in EXECUTED_LOCK_ACTIONS: continue
                        if not action.get('isInProgress', False): continue  
                        
                        target = None
                        for cid in PICK_PRIORITIES:
                            if cid == 0 or (cid not in banned and cid not in all_picks):
                                target = cid
                                break
                        
                        if target is not None and action['championId'] != target:
                            await connection.request('patch', f"/lol-champ-select/v1/session/actions/{action_id}", json={'championId': target})
                        
                        time_left_ms = session.get('timer', {}).get('adjustedTimeLeftInPhase', 0)
                        time_left_sec = time_left_ms / 1000.0
                        wait_time = time_left_sec - 10.0
                        
                        EXECUTED_LOCK_ACTIONS.add(action_id)
                        
                        if wait_time > 0:
                            await asyncio.sleep(wait_time)
                        
                        loop = asyncio.get_event_loop()
                        if target == 0:
                            loop.run_in_executor(None, click_bravery_button)
                        else:
                            time.sleep(1)
                            loop.run_in_executor(None, click_lock_in_button)
                        return

class AutoQueueApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Kraken")
        self.geometry("400x520")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        ctk.set_appearance_mode("dark")
        
        ctk.CTkLabel(self, text="Kraken LoL AutoQueue Client", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=20)
        
        self.pick_entries = []
        for i in range(4):
            e = ctk.CTkEntry(self, placeholder_text=f"Pick Option {i+1}", width=250)
            e.pack(pady=5)
            e.bind('<KeyRelease>', lambda ev, e=e: self.autocomplete(ev, e))
            self.pick_entries.append(e)
            
        self.ban_entry = ctk.CTkEntry(self, placeholder_text="Ban Champion", width=250, border_color="#c42b2b")
        self.ban_entry.pack(pady=(20, 10))
        self.ban_entry.bind('<KeyRelease>', lambda ev, e=self.ban_entry: self.autocomplete(ev, e))
        
        self.offline_checkbox = ctk.CTkCheckBox(self, text="Appear Offline", command=self.toggle_offline)
        self.offline_checkbox.pack(pady=5)
        
        self.autorune_checkbox = ctk.CTkCheckBox(self, text="Auto Runes", command=self.toggle_autorunes)
        self.autorune_checkbox.pack(pady=5)
        
        btn_f = ctk.CTkFrame(self, fg_color="transparent")
        btn_f.pack(pady=10)
        self.start_btn = ctk.CTkButton(btn_f, text="Start", command=self.start_bot, fg_color="#1d8f3e", width=120)
        self.start_btn.pack(side="left", padx=10)
        self.cancel_btn = ctk.CTkButton(btn_f, text="Cancel", command=self.stop_bot, fg_color="#c42b2b", state="disabled", width=120)
        self.cancel_btn.pack(side="right", padx=10)
        
        ctk.CTkLabel(self, text="Made by Danka Ábel\nBubekotty#EUNE", font=ctk.CTkFont(size=11), text_color="gray").pack(side="bottom", pady=10)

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

    def start_bot(self):
        global PICK_PRIORITIES, BAN_CHAMPION_ID, APPEAR_OFFLINE, AUTO_RUNES, BOT_RUNNING, EXECUTED_LOCK_ACTIONS
        EXECUTED_LOCK_ACTIONS.clear()
        PICK_PRIORITIES = [CHAMP_NAME_TO_ID.get(e.get().lower().replace(" ",""), -1) if e.get().lower() != 'bravery' else 0 for e in self.pick_entries if e.get()]
        BAN_CHAMPION_ID = CHAMP_NAME_TO_ID.get(self.ban_entry.get().lower().replace(" ",""), None)
        APPEAR_OFFLINE = self.offline_checkbox.get()
        AUTO_RUNES = self.autorune_checkbox.get()
        BOT_RUNNING = True
        
        # UI elemek letiltása
        for entry in self.pick_entries:
            entry.configure(state="disabled")
        self.ban_entry.configure(state="disabled")
        
        self.start_btn.configure(state="disabled", text="Running...")
        self.cancel_btn.configure(state="normal")

    def stop_bot(self):
        global BOT_RUNNING
        BOT_RUNNING = False
        
        # UI elemek engedélyezése
        for entry in self.pick_entries:
            entry.configure(state="normal")
        self.ban_entry.configure(state="normal")
        
        self.start_btn.configure(state="normal", text="Start")
        self.cancel_btn.configure(state="disabled")

    def on_closing(self):
        self.stop_bot()
        self.destroy()

if __name__ == "__main__":
    AutoQueueApp().mainloop()