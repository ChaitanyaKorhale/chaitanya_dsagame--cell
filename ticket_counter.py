import json
import random
import threading
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import List, Optional


@dataclass
class Customer:
    cid: str
    name: str
    question: str
    options: List[str]
    answer_index: int
    anger: float = 0.0  # 0 to 100

    def to_dict(self) -> dict:
        return {
            "cid": self.cid,
            "name": self.name,
            "question": self.question,
            "options": self.options,
            "anger": round(self.anger, 1),
        }


class QueueNode:
    def __init__(self, customer: Customer, next_node: Optional["QueueNode"] = None):
        self.customer = customer
        self.next: Optional["QueueNode"] = next_node


class CustomerQueue:
    """FIFO Queue implemented with a singly linked list (front -> ... -> rear)."""

    def __init__(self):
        self.front: Optional[QueueNode] = None
        self.rear: Optional[QueueNode] = None
        self.count: int = 0

    def is_empty(self) -> bool:
        return self.front is None

    def enqueue(self, customer: Customer) -> None:
        node = QueueNode(customer)
        if self.rear is None:
            self.front = self.rear = node
        else:
            self.rear.next = node
            self.rear = node
        self.count += 1

    def dequeue(self) -> Optional[Customer]:
        if self.is_empty():
            return None
        removed = self.front.customer
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self.count -= 1
        return removed

    def peek(self) -> Optional[Customer]:
        return self.front.customer if self.front else None

    def to_list(self) -> List[Customer]:
        items: List[Customer] = []
        curr = self.front
        while curr:
            items.append(curr.customer)
            curr = curr.next
        return items

    def find_by_id(self, cid: str) -> Optional[Customer]:
        target = cid.strip().upper()
        curr = self.front
        while curr:
            if curr.customer.cid.upper() == target:
                return curr.customer
            curr = curr.next
        return None

    def delete_by_id(self, cid: str) -> Optional[Customer]:
        prev: Optional[QueueNode] = None
        curr = self.front
        target = cid.strip().upper()
        while curr:
            if curr.customer.cid.upper() == target:
                if prev is None:
                    self.front = curr.next
                else:
                    prev.next = curr.next
                if curr is self.rear:
                    self.rear = prev
                self.count -= 1
                return curr.customer
            prev = curr
            curr = curr.next
        return None


# Array-backed DSA Question Bank
QUESTION_BANK = [
    {
        "question": "Which data structure follows FIFO (First-In, First-Out)?",
        "options": ["Stack", "Queue", "Tree"],
        "answer_index": 1,
    },
    {
        "question": "Which operation removes the oldest element from a queue?",
        "options": ["Dequeue", "Push", "Heapify"],
        "answer_index": 0,
    },
    {
        "question": "What is the time complexity of array index access arr[i]?",
        "options": ["O(1)", "O(n)", "O(log n)"],
        "answer_index": 0,
    },
    {
        "question": "Which structure uses LIFO (Last-In, First-Out) ordering?",
        "options": ["Queue", "Graph", "Stack"],
        "answer_index": 2,
    },
    {
        "question": "Binary search requires the array to be:",
        "options": ["Sorted", "Circular", "Linked"],
        "answer_index": 0,
    },
    {
        "question": "In a min-heap priority queue, which element is at the root?",
        "options": ["Largest", "Smallest", "Middle"],
        "answer_index": 1,
    },
]

DEFAULT_NAMES = ["Aarav", "Diya", "Rohan", "Meera", "Kabir", "Ananya"]


class TicketCounterEngine:
    def __init__(self):
        self.lock = threading.Lock()
        self.queue = CustomerQueue()
        self.lives = 3
        self.score = 0
        self.tickets_sold = 0
        self.elapsed_seconds = 0
        self.game_ended = False
        self.won = False
        self.next_num = 1
        self.logs: List[str] = []
        self.reset()

    def _log(self, msg: str) -> None:
        mins, secs = divmod(self.elapsed_seconds, 60)
        self.logs.append(f"[{mins:02d}:{secs:02d}] {msg}")
        if len(self.logs) > 60:
            self.logs = self.logs[-60:]

    def _make_customer(self, cid: str, name: str, q_idx: Optional[int] = None) -> Customer:
        q = QUESTION_BANK[q_idx] if (q_idx is not None and 0 <= q_idx < len(QUESTION_BANK)) else random.choice(QUESTION_BANK)
        return Customer(
            cid=cid,
            name=name,
            question=q["question"],
            options=list(q["options"]),
            answer_index=q["answer_index"],
            anger=0.0,
        )

    def reset(self) -> dict:
        with self.lock:
            self.queue = CustomerQueue()
            self.lives = 3
            self.score = 0
            self.tickets_sold = 0
            self.elapsed_seconds = 0
            self.game_ended = False
            self.won = False
            self.next_num = 1
            self.logs = []
            for name in DEFAULT_NAMES:
                self.queue.enqueue(self._make_customer(f"C{self.next_num}", name))
                self.next_num += 1
            self._log("Started new game: 6 customers enqueued (FIFO).")
            return self._state_unlocked()

    def tick(self) -> dict:
        with self.lock:
            if not self.game_ended:
                self.elapsed_seconds += 1
                front = self.queue.peek()
                if front is not None:
                    front.anger = min(100.0, front.anger + 4.0)
                    if front.anger >= 100.0:
                        self._handle_angry_unlocked(front)
            return self._state_unlocked()

    def _handle_angry_unlocked(self, cust: Customer) -> None:
        self.queue.dequeue()
        self.lives -= 1
        self._log(f"{cust.cid} ({cust.name}) reached 100% anger and left! Lives left: {self.lives}.")
        if self.lives <= 0:
            self.lives = 0
            self.game_ended = True
            self.won = False
            self._log(f"GAME OVER! Final Score: {self.score}, Tickets Sold: {self.tickets_sold}.")
        elif self.queue.is_empty():
            self.game_ended = True
            self.won = True
            self._log(f"QUEUE CLEARED! Final Score: {self.score}.")

    def answer(self, chosen_idx: int) -> dict:
        with self.lock:
            if self.game_ended:
                return self._state_unlocked()
            front = self.queue.peek()
            if front is None:
                return self._state_unlocked()

            if chosen_idx == front.answer_index:
                self.queue.dequeue()
                self.tickets_sold += 1
                gain = max(10, 30 - int(front.anger // 5))
                self.score += gain
                self._log(f"SOLD ticket to {front.cid} ({front.name})! +{gain} pts. Dequeued.")
                if self.queue.is_empty():
                    self.game_ended = True
                    self.won = True
                    self._log(f"YOU WIN! All customers served. Score: {self.score}.")
            else:
                front.anger = min(100.0, front.anger + 25.0)
                self._log(f"Wrong answer for {front.cid} ({front.name})! Anger -> {int(front.anger)}%.")
                if front.anger >= 100.0:
                    self._handle_angry_unlocked(front)
            return self._state_unlocked()

    # --- CRUD Operations ---
    def create_customer(self, cid: str, name: str, q_idx: Optional[int]) -> dict:
        with self.lock:
            cid = cid.strip() or f"C{self.next_num}"
            name = name.strip() or random.choice(DEFAULT_NAMES)
            if self.queue.find_by_id(cid):
                self._log(f"ERROR (Create): ID '{cid}' already exists in queue.")
                return self._state_unlocked()
            if cid.upper() == f"C{self.next_num}":
                self.next_num += 1
            cust = self._make_customer(cid, name, q_idx)
            self.queue.enqueue(cust)
            if self.game_ended and self.lives > 0:
                self.game_ended = False
                self.won = False
            self._log(f"CREATE (Enqueue): Added {cust.cid} ({cust.name}) at rear of queue.")
            return self._state_unlocked()

    def read_queue(self) -> dict:
        with self.lock:
            items = self.queue.to_list()
            if not items:
                self._log("READ QUEUE: [EMPTY]")
            else:
                line = " -> ".join(f"{c.cid}:{c.name}({int(c.anger)}%)" for c in items)
                self._log(f"READ QUEUE ({len(items)}): FRONT [{line}] REAR")
            return self._state_unlocked()

    def update_customer(self, cid: str, new_name: str, q_idx: Optional[int]) -> dict:
        with self.lock:
            cust = self.queue.find_by_id(cid)
            if not cust:
                self._log(f"ERROR (Update): Customer '{cid}' not found in queue.")
                return self._state_unlocked()
            if new_name.strip():
                cust.name = new_name.strip()
            if q_idx is not None and 0 <= q_idx < len(QUESTION_BANK):
                q = QUESTION_BANK[q_idx]
                cust.question = q["question"]
                cust.options = list(q["options"])
                cust.answer_index = q["answer_index"]
            self._log(f"UPDATE: Updated {cust.cid} (Name='{cust.name}').")
            return self._state_unlocked()

    def delete_customer(self, cid: str) -> dict:
        with self.lock:
            removed = self.queue.delete_by_id(cid)
            if not removed:
                self._log(f"ERROR (Delete): Customer '{cid}' not found in queue.")
            else:
                self._log(f"DELETE: Removed {removed.cid} ({removed.name}) from queue.")
            return self._state_unlocked()

    def _state_unlocked(self) -> dict:
        items = [c.to_dict() for c in self.queue.to_list()]
        return {
            "lives": self.lives,
            "score": self.score,
            "tickets_sold": self.tickets_sold,
            "elapsed_seconds": self.elapsed_seconds,
            "game_ended": self.game_ended,
            "won": self.won,
            "queue": items,
            "front": items[0] if items else None,
            "question_bank": [q["question"] for q in QUESTION_BANK],
            "logs": self.logs,
        }


ENGINE = TicketCounterEngine()

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Ticket Counter — Answer to Sell (FIFO Queue + Array)</title>
<style>
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
  body { margin: 0; background: #FFF8E7; color: #1F2937; }
  header { background: #FF7A1A; color: white; padding: 14px 24px; display: flex; justify-content: space-between; align-items: center; }
  header h1 { margin: 0; font-size: 20px; letter-spacing: 0.5px; }
  .btn { border: none; border-radius: 8px; padding: 9px 14px; font-weight: 700; cursor: pointer; transition: 0.15s; }
  .btn:hover { opacity: 0.92; transform: translateY(-1px); }
  .btn:disabled { opacity: 0.45; cursor: not-allowed; transform: none; }
  .container { max-width: 1120px; margin: 18px auto; padding: 0 16px; display: grid; grid-template-columns: 2fr 1fr; gap: 16px; }
  .card { background: white; border-radius: 12px; padding: 16px; box-shadow: 0 2px 10px rgba(0,0,0,0.06); margin-bottom: 16px; }
  .card h2 { margin: 0 0 12px; font-size: 15px; color: #374151; border-bottom: 1px solid #F3F4F6; padding-bottom: 8px; }
  .stage { background: #FEF3C7; border: 2px solid #F59E0B; border-radius: 12px; padding: 16px; display: flex; align-items: center; gap: 16px; min-height: 165px; overflow-x: auto; }
  .booth { min-width: 115px; background: #7C3AED; color: white; border-radius: 10px; padding: 12px; text-align: center; border: 2px solid #4C1D95; }
  .booth .tag { background: #FACC15; color: #1F2937; font-weight: 800; padding: 3px 6px; border-radius: 6px; font-size: 12px; }
  .queue-row { display: flex; gap: 12px; align-items: center; }
  .cust { width: 84px; background: white; border: 2px solid #93C5FD; border-radius: 10px; padding: 8px; text-align: center; }
  .cust.front { border-color: #EA580C; background: #FFF7ED; box-shadow: 0 0 0 3px rgba(234,88,12,0.2); }
  .anger-bar { height: 7px; background: #E5E7EB; border-radius: 99px; overflow: hidden; margin-bottom: 6px; }
  .anger-fill { height: 100%; transition: width 0.3s; }
  .avatar { width: 36px; height: 36px; border-radius: 50%; margin: 0 auto 4px; display: flex; align-items: center; justify-content: center; color: white; font-weight: 800; font-size: 12px; background: #3B82F6; }
  .cust.front .avatar { background: #F97316; }
  .q-box { font-size: 18px; font-weight: 700; margin: 10px 0 14px; color: #111827; }
  .opts { display: flex; gap: 10px; flex-wrap: wrap; }
  .opt-0 { background: #2563EB; color: white; }
  .opt-1 { background: #059669; color: white; }
  .opt-2 { background: #7C3AED; color: white; }
  .crud-grid { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
  input, select { padding: 8px 10px; border: 1px solid #D1D5DB; border-radius: 8px; font-size: 13px; }
  .stats { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .stat { background: #F9FAFB; padding: 10px; border-radius: 8px; font-weight: 700; }
  .log { height: 320px; overflow-y: auto; background: #111827; color: #E5E7EB; font-family: Consolas, monospace; font-size: 12px; padding: 10px; border-radius: 8px; line-height: 1.5; }
  .banner { padding: 10px 14px; border-radius: 8px; font-weight: 700; margin-bottom: 12px; display: none; }
</style>
</head>
<body>
<header>
  <h1>TICKET COUNTER — ANSWER TO SELL (FIFO Queue + Array)</h1>
  <button class="btn" style="background:#FFF8E7;color:#1F2937;" onclick="post('/api/reset')">Reset Game</button>
</header>

<div class="container">
  <div>
    <div id="banner" class="banner"></div>

    <div class="card">
      <h2>Theatre Counter &amp; Linked-List FIFO Queue (Front &rarr; Rear)</h2>
      <div class="stage">
        <div class="booth">
          <div class="tag">TICKETS</div>
          <div style="margin:10px 0;font-weight:700;">SELLER</div>
          <div style="font-size:11px;opacity:0.85;">FRONT SERVED FIRST</div>
        </div>
        <div id="queueRow" class="queue-row"></div>
      </div>
    </div>

    <div class="card">
      <h2>Front Customer DSA Question (Array Question Bank)</h2>
      <div id="frontHeader" style="font-size:13px;font-weight:700;color:#6B7280;">Front Customer: —</div>
      <div id="questionText" class="q-box">Loading...</div>
      <div class="opts">
        <button id="opt0" class="btn opt-0" onclick="post('/api/answer', {idx: 0})">Option 1</button>
        <button id="opt1" class="btn opt-1" onclick="post('/api/answer', {idx: 1})">Option 2</button>
        <button id="opt2" class="btn opt-2" onclick="post('/api/answer', {idx: 2})">Option 3</button>
      </div>
    </div>

    <div class="card">
      <h2>Queue CRUD Manager (Create / Read / Update / Delete)</h2>
      <div class="crud-grid">
        <input id="cid" placeholder="ID (e.g. C7)" style="width:105px;" />
        <input id="cname" placeholder="Customer Name" style="width:150px;" />
        <select id="qselect" style="flex:1;min-width:210px;"></select>
      </div>
      <div class="crud-grid">
        <button class="btn" style="background:#10B981;color:white;" onclick="crudCreate()">Create (Enqueue)</button>
        <button class="btn" style="background:#3B82F6;color:white;" onclick="post('/api/read')">Read Queue</button>
        <button class="btn" style="background:#F59E0B;color:white;" onclick="crudUpdate()">Update Customer</button>
        <button class="btn" style="background:#EF4444;color:white;" onclick="crudDelete()">Delete by ID</button>
      </div>
    </div>
  </div>

  <div>
    <div class="card">
      <h2>Live Status</h2>
      <div class="stats">
        <div class="stat" style="color:#DC2626;">Lives: <span id="lives">♥♥♥</span></div>
        <div class="stat">Score: <span id="score">0</span></div>
        <div class="stat" style="color:#059669;">Sold: <span id="sold">0</span></div>
        <div class="stat">Time: <span id="timer">00:00</span></div>
      </div>
    </div>

    <div class="card">
      <h2>Operation &amp; Event Log</h2>
      <div id="logBox" class="log"></div>
    </div>
  </div>
</div>

<script>
let bankLoaded = false;

async function post(url, body = {}) {
  const res = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body)
  });
  const data = await res.json();
  render(data);
}

function crudCreate() {
  post('/api/create', {
    cid: document.getElementById('cid').value,
    name: document.getElementById('cname').value,
    q_idx: parseInt(document.getElementById('qselect').value, 10)
  });
  document.getElementById('cid').value = '';
  document.getElementById('cname').value = '';
}

function crudUpdate() {
  post('/api/update', {
    cid: document.getElementById('cid').value,
    name: document.getElementById('cname').value,
    q_idx: parseInt(document.getElementById('qselect').value, 10)
  });
}

function crudDelete() {
  post('/api/delete', { cid: document.getElementById('cid').value });
  document.getElementById('cid').value = '';
}

function render(s) {
  if (!bankLoaded && s.question_bank) {
    const sel = document.getElementById('qselect');
    sel.innerHTML = s.question_bank.map((q, i) => `<option value="${i}">${i+1}. ${q}</option>`).join('');
    bankLoaded = true;
  }

  document.getElementById('lives').textContent = '♥'.repeat(s.lives) + '♡'.repeat(Math.max(0, 3 - s.lives));
  document.getElementById('score').textContent = s.score;
  document.getElementById('sold').textContent = s.tickets_sold;
  const mins = String(Math.floor(s.elapsed_seconds / 60)).padStart(2, '0');
  const secs = String(s.elapsed_seconds % 60).padStart(2, '0');
  document.getElementById('timer').textContent = `${mins}:${secs}`;

  const banner = document.getElementById('banner');
  if (s.game_ended) {
    banner.style.display = 'block';
    banner.style.background = s.won ? '#D1FAE5' : '#FEE2E2';
    banner.style.color = s.won ? '#065F46' : '#991B1B';
    banner.textContent = s.won
      ? `YOU WIN! All customers served. Final Score: ${s.score}`
      : `GAME OVER! Out of lives. Tickets Sold: ${s.tickets_sold}, Final Score: ${s.score}`;
  } else {
    banner.style.display = 'none';
  }

  const qRow = document.getElementById('queueRow');
  if (!s.queue.length) {
    qRow.innerHTML = '<div style="font-weight:700;color:#6B7280;">Queue is empty</div>';
  } else {
    qRow.innerHTML = s.queue.map((c, idx) => {
      const color = c.anger < 50 ? '#10B981' : (c.anger < 80 ? '#F59E0B' : '#EF4444');
      return `
        <div class="cust ${idx === 0 ? 'front' : ''}">
          <div class="anger-bar"><div class="anger-fill" style="width:${c.anger}%;background:${color};"></div></div>
          <div class="avatar">${c.cid}</div>
          <div style="font-weight:700;font-size:12px;">${c.name}</div>
          <div style="font-size:11px;color:#DC2626;">${Math.round(c.anger)}%</div>
          <div style="font-size:10px;color:#6B7280;">${idx === 0 ? 'FRONT' : '#' + (idx + 1)}</div>
        </div>`;
    }).join('');
  }

  const btns = [document.getElementById('opt0'), document.getElementById('opt1'), document.getElementById('opt2')];
  if (s.game_ended || !s.front) {
    document.getElementById('frontHeader').textContent = 'Front Customer: None';
    document.getElementById('questionText').textContent = s.game_ended
      ? 'Click "Reset Game" to play again.'
      : 'All customers served! Use Create (Enqueue) to add more customers.';
    btns.forEach(b => b.disabled = true);
  } else {
    document.getElementById('frontHeader').textContent =
      `Front Customer: ${s.front.cid} — ${s.front.name} (Anger: ${Math.round(s.front.anger)}%)`;
    document.getElementById('questionText').textContent = s.front.question;
    s.front.options.forEach((opt, i) => {
      btns[i].textContent = opt;
      btns[i].disabled = false;
    });
  }

  const logBox = document.getElementById('logBox');
  logBox.innerHTML = s.logs.map(line => `<div>${line}</div>`).join('');
  logBox.scrollTop = logBox.scrollHeight;
}

setInterval(() => post('/api/tick'), 1000);
post('/api/state');
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        raw = HTML_PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

        if self.path == "/api/state":
            with ENGINE.lock:
                self._send_json(ENGINE._state_unlocked())
        elif self.path == "/api/tick":
            self._send_json(ENGINE.tick())
        elif self.path == "/api/reset":
            self._send_json(ENGINE.reset())
        elif self.path == "/api/answer":
            self._send_json(ENGINE.answer(int(body.get("idx", -1))))
        elif self.path == "/api/create":
            self._send_json(ENGINE.create_customer(body.get("cid", ""), body.get("name", ""), body.get("q_idx")))
        elif self.path == "/api/read":
            self._send_json(ENGINE.read_queue())
        elif self.path == "/api/update":
            self._send_json(ENGINE.update_customer(body.get("cid", ""), body.get("name", ""), body.get("q_idx")))
        elif self.path == "/api/delete":
            self._send_json(ENGINE.delete_customer(body.get("cid", "")))
        else:
            self.send_error(404)

    def log_message(self, format: str, *args) -> None:
        pass  # Keep VS Code terminal clean


if __name__ == "__main__":
    PORT = 8765
    server = HTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}"
    print(f"Ticket Counter UI running at {url} (Press Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")