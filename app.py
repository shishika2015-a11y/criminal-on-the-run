from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
import uuid
import random
from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# ===== 画像バス対応表 =====
CARD_IMG = {
    "逃亡犯": "/static/cards/逃亡犯.png",
    "刑事": "/static/cards/刑事.png",
    "通報者": "/static/cards/通報者.png",
    "共犯者": "/static/cards/共犯者.png",
    "隠れ家": "/static/cards/隠れ家.png",
    "超能力者": "/static/cards/超能力者.png",
    "裏取引": "/static/cards/裏取引.png",
    "証拠隠滅": "/static/cards/証拠隠滅.png",
    "混乱": "/static/cards/混乱.png",
    "警察犬": "/static/cards/警察犬.png",
    "目撃情報": "/static/cards/目撃情報.png",
    "市民": "/static/cards/市民.png",
    "裏": "/static/cards/裏.png",
}

# CARD_IMG = {
#     "犯人": "/static/cards/犯人.png",
#     "探偵": "/static/cards/探偵.png", 
#     "アリバイ": "/static/cards/アリバイ.png",     
#     "第一発見者": "/static/cards/第一発見者.png",     
#     "少年": "/static/cards/少年.png",
#     "いぬ": "/static/cards/いぬ.png",
#     "情報操作": "/static/cards/情報操作.png",
#     "取引": "/static/cards/取引.png",
#     "たくらみ": "/static/cards/たくらみ.png",
#     "目撃者": "/static/cards/目撃者.png",
#     "一般人": "/static/cards/一般人.png",
#     "うわさ": "/static/cards/うわさ.png",
# }

# ===== グローバル状態(変数) =====
players = {}
deck = []
turn_order = [] 
criminal_team = []
game_started = False

game_state = {
    "start_step": None,
    "turn_order_mode": None,

    "current_turn": 0,
    "discard": [],
    "first_turn": True,

    #ゲームの結果
    "winner": [],
    "loser" : [],
    "result": None,
    "occupation": None,
    "game_over": True,

    "message": None,
    "animation":None,

    "detective_step": None,
    "detective_player": None,
    "detective_target": None,
    
    "witness_step": None,
    "witness_from": None,
    "witness_target": None,

    "trade_step": None,
    "trade_from": None,
    "trade_target": None,
    "trade_from_card": None,
    "trade_target_card": None,
    "trade_card": None,
    
    "dog_step": None,
    "dog_player": None,
    "dog_target":None,
    "dog_card" :None,
    "dog_result": None,
    
    "boy_step": None,
    "boy_player": None,
    "boy_target": None,
    
    "info_operation_step": None,
    "info_operation_selected": {},
    "info_operation_ready": False,
    "info_operation_executed": False,
    "info_operation_target": None,

    "uwasa_active": False,
    "uwasa_step": 0,
    "uwasa_turn": 0,
    "uwasa_order": [],
    "uwasa_from": {},
    "last_uwasa_action": None,

    "hands": {},
    "field_cards": [],
}

# ===== game_state初期化 =====
def reset_game_state():
    game_state.update({
        "start_step": None,
        "turn_order_mode": None,

        "current_turn": 0,
        "discard": [],
        "first_turn": True,

        "winner": [],
        "loser": [],
        "result": None,
        "occupation": None,

        "message": None,
        "animation": None,

        "detective_step": None,
        "detective_player": None,
        "detective_target": None,

        "witness_step": None,
        "witness_from": None,
        "witness_target": None,

        "trade_step": None,
        "trade_from": None,
        "trade_target": None,
        "trade_from_card": None,
        "trade_target_card": None,
        "trade_card": None,

        "dog_step": None,
        "dog_player": None,
        "dog_target": None,
        "dog_card": None,
        "dog_result": None,

        "boy_step": None,
        "boy_player": None,
        "boy_target": None,

        "info_operation_step": None,
        "info_operation_selected": {},
        "info_operation_ready": False,
        "info_operation_executed": False,
        "info_operation_target": None,

        "uwasa_active": False,
        "uwasa_step": 0,
        "uwasa_turn": 0,
        "uwasa_order": [],
        "uwasa_from": {},
        "last_uwasa_action": None,

        "hands": {},
        "field_cards": [],
    })
   
# ===== 勝敗を渡す関数 =====
def end_game(winners, losers, result, occupation=None):
    game_state["winner"] = winners
    game_state["loser"] = losers
    game_state["result"] = result
    game_state["occupation"] = occupation

    for sid in players:
        if players[sid]["name"] in winners:
            players[sid]["score"] += 1

    for sid in players:
        if players[sid]["name"] in losers:
            players[sid]["score"] -= 1

# ===== 誰が逃亡犯か確認する関数 =====
def get_criminal_player():

    for pid in players:
        if "逃亡犯" in players[pid]["cards"]:
            return pid
        
    return None

def criminal_team_names():
    return [
        players[sid]["name"]
        for sid in criminal_team
    ]

# ===== ターンの進行 =====
def next_turn():
    game_state["current_turn"] += 1

    if game_state["current_turn"] >= len(turn_order):
        game_state["current_turn"] = 0

# ===== カードの効果 =====
#逃亡犯(revised)
def play_criminal(session_id):

    losers = []
    
    winners = criminal_team_names()
    criminal_name = players[session_id]["name"]
    if criminal_name not in winners:
        winners.append(criminal_name)
    
    end_game(
        winners = winners,
        losers = losers,
        result = "逃亡犯は逃げ切った！",
        occupation = "逃亡犯"
    )

#刑事(revised)
def play_detective(session_id):
    game_state["detective_step"] = "searching"
    game_state["detective_player"] = session_id
    return RedirectResponse("/game", status_code=303)

#警察犬(revised)
def play_dog(session_id):
    game_state["dog_step"] = "target"
    game_state["dog_player"] = session_id
    return RedirectResponse("/game", status_code=303)

#超能力者(revised)
def play_boy(session_id):
    game_state["boy_step"] = "active"
    game_state["boy_player"] = session_id
    return RedirectResponse("/game", status_code=303)

#共犯者(revised)
def play_conspiracy(session_id):
    if session_id not in criminal_team:
        criminal_team.append(session_id)

#裏取引(revised)
def play_trade(session_id): 
    cards = players[session_id]["cards"]

    if len(cards) == 0:
        next_turn()
        return RedirectResponse("/game", status_code=303)
    
    return RedirectResponse("/trade_target")
        
#目撃情報(revised)
def play_witness(session_id):
    game_state["witness_step"] = "target"
    game_state["witness_from"] = session_id
    return RedirectResponse("/game", status_code=303)
    
#証拠隠滅(revised)
def play_info_operation(session_id):
    cards = players[session_id]["cards"] 

    if len(cards) == 0:
        next_turn()
        return RedirectResponse("/game", status_code=303)
    
    game_state["animation"] = "shake"
    game_state["info_operation_step"] = "active"
    game_state["info_operation_selected"] = {}
    
    return RedirectResponse("/game", status_code=303)

# 証拠隠滅時のカードを渡す人
def get_next_player(session_id):

    index = turn_order.index(session_id)
    next_index = (index + 1) % len(turn_order)
    return turn_order[next_index]

#混乱(revisede)
def play_uwasa(cards, session_id):
    cards= players[session_id]["cards"]

    if len(cards) == 0:
        next_turn()
        return RedirectResponse("/game", status_code=303)
    
    idx = turn_order.index(session_id)

    game_state["uwasa_active"] = True
    game_state["uwasa_step"] = 0

    uwasa_order, uwasa_from = generate_uwasa(turn_order, session_id)

    game_state["uwasa_order"] = uwasa_order
    game_state["uwasa_from"] = uwasa_from
        
    game_state["uwasa_turn"] = idx
    game_state["uwasa_started_by"] = session_id

    return RedirectResponse("/game")

 # ===== うわさカードに関する関数 =====
def execute_uwasa_step(game_state):
    step = game_state["uwasa_step"]
    order = game_state["uwasa_order"]

    if step >= len(order):
        game_state["uwasa_active"] = False
        game_state["last_uwasa_action"] = None

        # ★ターン進行（ここがステップ7）
        game_state["current_turn"] += 1

        if game_state["current_turn"] >= len(turn_order):
            game_state["current_turn"] = 0

        return
    
    player = order[step]
    from_player = game_state["uwasa_from"][player]

    if not players[from_player]["cards"]:
        game_state["uwasa_step"] += 1
        return
    
    card = players[from_player]["cards"].pop()

    # 発動者に渡す
    players[player]["cards"].append(card)

    # 表示用に保存（ここ重要）
    game_state["last_uwasa_action"] = {
        "to": player,
        "from": from_player,
        "card": card
    }

    game_state["uwasa_step"] += 1

def generate_uwasa(turn_order, starter):
    """
    うわさカード用：
    - uwasa_order: 処理順（逆回り）
    - uwasa_from: 誰からカードを取るか
    """

    n = len(turn_order)

    # ① 処理順（逆順）
    # 発動者の位置
    start = turn_order.index(starter)

    uwasa_order = []

    for i in range(n):
        uwasa_order.append(turn_order[(start - i) % n])

    # ② 取得元マップ
    uwasa_from = {}
    
    for player in uwasa_order:
        idx = turn_order.index(player)
        from_player = turn_order[(idx + 1) % n]
        uwasa_from[player] = from_player

    return uwasa_order, uwasa_from  
 
# ===== トップページ =====
@app.get("/")
def home(request: Request):

    session_id = request.cookies.get("session_id")

    if session_id in players:
        return RedirectResponse("/lobby")

    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )

# ===== 参加 =====
@app.post("/join")
def join(player_name: str = Form("")):

    if player_name == "":
        return HTMLResponse("名前を入力してください")
    
    for p in players.values():
        if p["name"] == player_name:
            return HTMLResponse("同じ名前がいます")
        
    # セッション作成（誰か識別する鍵）    
    session_id = str(uuid.uuid4())
    players[session_id] = {
        "name": player_name,
        "cards": [],
        "score": 0,
        "message": None,
    }
    
    turn_order.append(session_id)

    response = RedirectResponse(
        url = "/lobby",
        status_code = 303
    )
    
    response.set_cookie(
        key = "session_id",
        value = session_id
    )

    return response

# ===== ロビー画面 =====
@app.get("/lobby")
def lobby(request: Request):
    
    session_id = request.cookies.get("session_id")
    
    if session_id not in players:
        return RedirectResponse("/")
    
    if game_state["turn_order_mode"] == "choice":
        return RedirectResponse("/turn_order", status_code=303)
    
    if game_started:
        return RedirectResponse("/game")

    player_name = players[session_id]["name"]

    return templates.TemplateResponse(
        request=request,
        name="lobby.html",
        context={
            "player_name": player_name,
            "players": players.values(),
            "player_count": len(players),
            "game_state": game_state,
        }
    )

#退出の処理
@app.get("/leave_game")
def leave_game(request: Request):

    session_id = request.cookies.get("session_id")
    
    if session_id in players:
        del players[session_id]

    if session_id in turn_order:
        turn_order.remove(session_id)

    game_state["start_step"] = None

    return RedirectResponse("/", status_code=303)

#メンバー決定ボタン
@app.get("/confirm_start")
def confirm_start():

    game_state["start_step"] = "confirmed"

    return RedirectResponse(
         "/lobby",
         status_code=303
     )

#ターン順ランダムで決定
@app.get("/turn_order_random")
def turn_order_random():

    turn_order = list(players.keys())
    random.shuffle(turn_order)

    return RedirectResponse("/start", status_code=303)

#ターン順手動で決定
@app.get("/turn_order_manual")
def turn_order_manual():

    game_state["turn_order_mode"] = "choice"

    return RedirectResponse("/turn_order", status_code=303)

# ===== 順序画面 =====
@app.get("/turn_order")
def turn_order_choice(request: Request):
    
    if game_started:
            return RedirectResponse("/game")
    
    return templates.TemplateResponse(
        request=request,
        name="turn_oder.html",
        context=
        {
            "players": players,
            "turn_order": turn_order,
        }
    )

#ターン決定ボタン
@app.get("/confirm_turn_order")
def confirm_turn_order():

    return RedirectResponse("/start", status_code=303)

#順序変更ボタン
@app.get("/move_down/{index}")
def move_down(index: int):

    if index < len(players) - 1:
        turn_order[index], turn_order[index + 1] = turn_order[index + 1], turn_order[index]

    return RedirectResponse("/turn_order", status_code=303)

# ===== ゲーム開始（役職配布） =====
@app.get("/start")
def start():

    global game_started, deck, turn_order, criminal_team

    #ゲーム開始
    if game_started:
        return RedirectResponse("/game") 
    
    game_started = True

    #初期化
    reset_game_state()
    
    #カードの種類
    all_cards = (
        ["逃亡犯"] * 1 +
        ["警察犬"] * 1 +
        ["通報者"] * 1 +
        ["超能力者"] * 1 +
        ["市民"] * 2 +
        ["共犯者"] * 2 +
        ["目撃情報"] * 3 +
        ["証拠隠滅"] * 3 +
        ["刑事"] * 4 +
        ["混乱"] * 4 +
        ["隠れ家"] * 5 +
        ["裏取引"] * 5
    )

    # 人数別の固定カード
    if len(players) == 3:
        deck = [
            "通報者",
            "逃亡犯",
            "刑事",    
            "隠れ家",
            #"隠れ家",
            #"共犯者",
            "警察犬",
            #"目撃情報",
            #"超能力者",
            #"混乱",
            #"裏取引",
            #"証拠隠滅"
        ]
        random_count = 7

    elif len(players) == 4:
        deck = [
            "通報者",
            "逃亡犯",
            "刑事",
            "隠れ家",
            "隠れ家",
            "共犯者"
        ]
        random_count = 10

    elif len(players) == 5:
        deck = [
            "通報者",
            "逃亡犯",
            "刑事",
            "隠れ家",
            "隠れ家",
            "共犯者"
        ]
        random_count = 14

    elif len(players) == 6:
        deck = [
            "通報者",
            "逃亡犯",
            "刑事",
            "刑事",
            "隠れ家",
            "隠れ家",
            "共犯者",
            "共犯者"
        ]
        random_count = 16

    elif len(players) == 7:
        deck = [
            "通報者",
            "逃亡犯",
            "刑事",
            "刑事",
            "隠れ家",
            "隠れ家",
            "隠れ家",
            "共犯者",
            "共犯者"
        ]
        random_count = 19

    elif len(players) == 8:
        deck = all_cards.copy()
        random_count = 0

    else:
        return HTMLResponse(
            "<h1>3〜8人でプレイしてください</h1>"
        )

    # 8人以外はランダムカード追加
    if len(players) < 8:

        remaining_cards = all_cards.copy()

        for card in deck:
            remaining_cards.remove(card)

        random.shuffle(remaining_cards)

        deck += remaining_cards[:random_count]

    # 最後にシャッフル
    random.shuffle(deck)

    #カードを４枚配布
    for session_id in players:
        players[session_id]["cards"] = []
        for _ in range(4):
            if deck:
                card = deck.pop()
                players[session_id]["cards"].append(card)

    #ゲーム開始の初めの人を決める
    for session_id in players:
        if "通報者" in players[session_id]["cards"]:
            game_state["current_turn"] = turn_order.index(session_id)
            break
    
    return RedirectResponse("/game")

# ===== ゲーム画面 =====
@app.get("/game", response_class=HTMLResponse)
def game(request: Request):

    session_id = request.cookies.get("session_id")

    #不正アクセス防止
    if session_id not in players:
        return RedirectResponse("/")
    
    #初期化防止
    if not game_started:
        return RedirectResponse("/start", status_code=303)
    
    #勝敗の表示
    if game_state["result"] is not None: 
        return templates.TemplateResponse(
        request=request,     
        name="winner.html",
        context={
            "request": request,
            "winner": game_state["winner"],
            "loser": game_state["loser"],
            "occupation": game_state["occupation"],
            "result": game_state["result"],
            "players": players
        }
    )  
    
    #何周目か確認
    round_number = len(game_state["discard"]) // len(players)
    #今ターンのプレイヤー名とID
    current_player_id = turn_order[game_state["current_turn"]]
    current_player_name = players[current_player_id]["name"]
    #ターンの順番を表示
    turn_order_text = " → ".join(
        players[s]["name"]
        for s in turn_order
    )

    turn_order_text += " → " + players[turn_order[0]]["name"]
    
    turn_order_list = []

    for i, pid in enumerate(turn_order):

        name = players[pid]["name"]

        if i == game_state["current_turn"]:
            name = f"【{name}】"

        turn_order_list.append(name)

    turn_order_text = " → ".join(turn_order_list)
    #自分のターンか？
    is_my_turn = (session_id == turn_order[game_state["current_turn"]])

    player = players[session_id]

    cards = player["cards"]
    
    #役職 振り分け
    criminal_player = get_criminal_player()
    if session_id == criminal_player:
        role = "逃亡犯"
    elif session_id in criminal_team:
        role = "共犯者"
    else:
        role = "市民"
    
    animation = game_state["animation"]
    game_state["animation"] = None

    #　証拠隠滅でカードを渡す相手
    target_id = get_next_player(session_id)
    target_name = players[target_id]["name"]
    
    return templates.TemplateResponse(
            request=request,
            name="game.html",
            context={
            "players": players,
            "session_id": session_id,
            "player": player,
            "cards": cards,
            "role": role,

            "turn_order_text": turn_order_text,
            "current_player_name": current_player_name,
            
            "is_my_turn": is_my_turn,
            "round_number": round_number,
            "turn_order": turn_order,

            "card_img": CARD_IMG,

            "game_state": game_state,
            "discards": game_state["discard"],

            "animation": animation,

            "info_operation_target": target_name
        }
    )

@app.get("/play")
def play_card(request: Request,card_index: int):
    
    session_id = request.cookies.get("session_id")

    #不正アクセス防止
    if session_id not in players:
        return RedirectResponse("/")
    
    #表示の初期化
    players[session_id]["message"] = None
    
    if session_id != turn_order[game_state["current_turn"]]:
        players[session_id]["message"] = "あなたのターンではありません"
        return RedirectResponse("/game", status_code=303)
    
    cards = players[session_id]["cards"]

    #範囲外アクセス防止
    if card_index >= len(cards):
        return RedirectResponse("/game")
    
    used_card = cards[card_index]

    #最初は通報者カードしか出せない
    if game_state["first_turn"] and used_card != "通報者":
        players[session_id]["message"] = "最初は通報者カードしか出せません"
        return RedirectResponse("/game", status_code=303)
    
    if used_card =="通報者":
        game_state["first_turn"] = False
    
    round_number = len(game_state["discard"]) // len(players)

    # 1周目では刑事カードは出せない（例外あり）
    if round_number < 1 and used_card == "刑事":

        hand = players[session_id]["cards"]

        detective_count = hand.count("刑事")
        fugitive_count = hand.count("逃亡犯")

        # 例外条件
        can_use = (
            detective_count == 4 or
            (detective_count == 3 and fugitive_count == 1)
        )

        if not can_use:
            players[session_id]["message"] = "まだ刑事カードは出せません（2周目から）"
            return RedirectResponse("/game", status_code=303)

    #逃亡犯カードは最後まで出せない
    if used_card == "犯人" and len(cards) > 1:
        players[session_id]["message"] = "逃亡者カードは最後まで出せません！"
        return RedirectResponse("/game", status_code=303)
    
    used_card = cards.pop(card_index)

    game_state["discard"].insert(0, {
        "player": players[session_id]["name"],
        "card": used_card
    })
  
    #カードの効果
    if used_card=="逃亡犯":
         play_criminal(session_id)

    elif used_card=="刑事":
        return play_detective(session_id)
    
    elif used_card == "共犯者":
        play_conspiracy(session_id)

    elif used_card == "裏取引":
        return play_trade(session_id)
        
    elif used_card == "目撃情報":
        return play_witness(session_id)
    
    elif used_card == "警察犬":  
        return play_dog(session_id)
    
    elif used_card == "超能力者":
        return play_boy(session_id)
    
    elif used_card == "証拠隠滅":
        return play_info_operation(session_id)

    elif used_card == "混乱":
        return play_uwasa(cards, session_id)
    
    #ターンの進行
    next_turn()
    
    return RedirectResponse("/game")   

@app.get("/detective_guess")
def detective_guess(request: Request,target: str):

    session_id = request.cookies.get("session_id")

    criminal_player = get_criminal_player()
    game_state["detective_target"] = target

    if target == criminal_player:
        cards = players[criminal_player]["cards"]

        if "隠れ家" not in cards:
        
            losers = [players[criminal_player]["name"]]

            for sid in criminal_team:
               name = players[sid]["name"]

               if name not in losers:
                   losers.append(name)
            
            if session_id in criminal_team:

                end_game(
                    winners=[],
                    losers = losers,
                    result = "犯人は逮捕された。しかし告発したのは共犯者だった。勝者なし！"
                )
            else:
                end_game(
                    winners=[players[session_id]["name"]],
                    losers=losers,
                    result="犯人逮捕！",
                    occupation="刑事"
                    )
        
        else:
            game_state["detective_step"] = "result"
            
    else:
        game_state["detective_step"] = "result"

    return RedirectResponse("/game", status_code=303)

@app.get("/detective_finish")
def detective_finish():

    game_state["detective_step"] = None
    game_state["detective_player"] = None

    # ターン進行
    next_turn()

    return RedirectResponse("/game", status_code=303)

@app.get("/trade_target")
def trade_target(request: Request):

    session_id = request.cookies.get("session_id")

    game_state["trade_from"] = session_id
    game_state["trade_step"] = "target"

    return RedirectResponse("/game", status_code=303)

@app.get("/trade_mycard")
def trade_mycard(request: Request,target: str):

    session_id = request.cookies.get("session_id")
 
    game_state["trade_from"] = session_id
    game_state["trade_target"] = target
    game_state["trade_step"] = "mycard"

    return RedirectResponse("/game", status_code=303)

@app.get("/trade_wait")
def trade_wait(request: Request,card_index: int):

    game_state["trade_card"] = card_index
    game_state["trade_step"] = "wait"

    return RedirectResponse("/game", status_code=303)

@app.get("/trade_complete")
def trade_complete(card_index: int):

    from_id = game_state["trade_from"]
    target_id = game_state["trade_target"]

    from_index = game_state["trade_card"]
    target_index = card_index

    card1 = players[from_id]["cards"][from_index]
    card2 = players[target_id]["cards"][target_index]

    players[from_id]["cards"][from_index] = card2
    players[target_id]["cards"][target_index] = card1
    
    #ゲームを進める
    next_turn()

    #交換し終わったら、初期化をして次の回に備える
    game_state["trade_from"] = None
    game_state["trade_target"] = None
    game_state["trade_card"] = None
    game_state["trade_step"] = None

    return RedirectResponse("/game")

@app.get("/witness_card")
def witness_card(request: Request, target: str):

    game_state["witness_target"] = target
    game_state["witness_step"] = "show"

    return RedirectResponse("/game", status_code=303)

@app.get("/witness_finish")
def witness_finish():
    
    game_state["witness_step"] = None
    game_state["witness_target"] = None
    game_state["witness_from"] = None
    
    #ターンの進行
    next_turn()

    return RedirectResponse("/game")

@app.get("/dog_cards")
def dog_cards(target: str):
    
    game_state["dog_step"] = "select"
    game_state["dog_target"] = target
    
    return RedirectResponse("/game", status_code=303)

@app.get("/dog_guess")
def dog_guess(card_index: int):

    game_state["dog_step"] = "result"
    target = game_state["dog_target"]
    selected_card = players[target]["cards"][card_index]
    game_state["dog_card"] = selected_card

    if selected_card == "逃亡犯":
        winner_id = game_state["dog_player"]
        criminal_player = get_criminal_player()
        losers = [players[criminal_player]["name"]]
        for sid in criminal_team:
            losers.append(players[sid]["name"])
        # game_state["winner"] = players[winner_id]["name"]
        # game_state["occupation"] = "いぬ"
        end_game(
            winners=[players[winner_id]["name"]],
            losers=losers,
            result="警察犬が犯人を見つけた！",
            occupation="警察犬"
        )
    else:
        
        game_state["dog_result"] = (
            f"{players[target]['name']}のカードは {selected_card} でした！"
        )

    return RedirectResponse("/game", status_code=303)

@app.get("/dog_finish")
def dog_finish():

    game_state["dog_step"] = None
    game_state["dog_result"] = None

    #ゲームを進める
    next_turn()

    return RedirectResponse("/game", status_code=303)

@app.get("/boy_reveal")
def boy_reveal(request: Request):
    
    criminal_player = get_criminal_player()

    game_state["boy_step"] = "reveal"
    game_state["boy_target"] = criminal_player

    return RedirectResponse("/game", status_code=303)

@app.get("/boy_finish")
def boy_finish():
    game_state["boy_step"] = None
    game_state["boy_target"] = None
    game_state["boy_player"] = None
    
    #ターンの進行
    next_turn()
    
    return RedirectResponse("/game", status_code=303)

@app.get("/info_operation_pick")
def info_operation_pick(request: Request, card_index: int):

    session_id = request.cookies.get("session_id")

    card = players[session_id]["cards"][card_index]

    game_state["info_operation_selected"][session_id] = card

    #全員揃った＆未実行なら実行
    if(
        len(game_state["info_operation_selected"]) >= len(players)
        and not game_state["info_operation_executed"]
    ):
    
       #情報操作実行
        game_state["info_operation_executed"] = True

        #逆順で循環処理
        order = list(turn_order)
        n = len(order)

        for i in range(n):
            giver_id = order[i]
            receiver_id = order[(i - 1) % n]

            card = game_state["info_operation_selected"][giver_id]

            #削除＆移動
            players[giver_id]["cards"].remove(card)
            players[receiver_id]["cards"].append(card)

        #ターンの進行
        next_turn()

        #初期化
        game_state["info_operation_step"] = None
        game_state["info_operation_selected"] = {}
        game_state["info_operation_executed"] = False
        game_state["info_operation_target"] = None

        return RedirectResponse("/game", status_code=303)

    return RedirectResponse("/game", status_code=303)

@app.get("/uwasa_take")
def uwasa_take(request: Request, card_index: int):

    session_id = request.cookies.get("session_id")

    # うわさ中でなければ戻る
    if not game_state["uwasa_active"]:
        return RedirectResponse("/game")

    step = game_state["uwasa_step"]

    player = game_state["uwasa_order"][step]

    # 自分の番以外は不可
    if session_id != player:
        return RedirectResponse("/game")

    from_player = game_state["uwasa_from"][player]

    if card_index >= len(players[from_player]["cards"]):
        return RedirectResponse("/uwasa_select")

    card = players[from_player]["cards"].pop(card_index)

    players[player]["cards"].append(card)

    game_state["last_uwasa_action"] = {
        "to": player,
        "from": from_player,
        "card": card
    }

    game_state["uwasa_step"] += 1

    # 全員終了した？
    if game_state["uwasa_step"] >= len(game_state["uwasa_order"]):

        game_state["uwasa_active"] = False
        game_state["last_uwasa_action"] = None

        # 通常ターンへ戻る
        next_turn()

    return RedirectResponse("/game")

@app.get("/clear_message")
def clear_message(request: Request):
    session_id = request.cookies.get("session_id")
    players[session_id]["message"] = None
    return RedirectResponse("/game", status_code=303)

@app.get("/reset")
def reset():
    
    global game_started

    game_started = False
    game_state["start_step"] = "waiting"
    game_state["turn_order_mode"] = "waiting"

    return RedirectResponse("/start")

@app.get("/change_members")
def change_members():

    global game_started, players, turn_order, deck
    global criminal_team

    game_started = False
    
    players = {}
    turn_order = []
    deck = []
    criminal_team = []

    reset_game_state()

    return RedirectResponse("/")