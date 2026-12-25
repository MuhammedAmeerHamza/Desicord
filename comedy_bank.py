"""Original Desicord comedy banks.

The lines are original combinations of curated Pakistani/desi setups and punchlines.
They are not quotations or imitations of any named comedian.
"""
from __future__ import annotations

import random
from collections import deque

CHAI_SETUPS = [
    "Pakistan mein chai ka scene alag hi hota hai",
    "Chai ke baghair subah aisi lagti hai",
    "Mehmaan ghar aa jayein to pehla sawaal hota hai",
    "Ammi kehti hain chai bana do, aur phir",
    "Office ki meeting mein chai mil jaye to",
    "Exam se pehle student ka asli sahara",
    "Barish shuru ho aur chai na ho to",
    "Hostel mein chai ka cup",
    "Raat ke do bajay chai peene wale",
    "Chai dhabay par dost ka confidence",
    "Salary aane ke baad pehla kharcha",
    "Bijli chali jaye magar chai ban rahi ho to",
    "Rishta dekhne aayein aur chai serve ho to",
    "Pakistan mein har problem ka pehla solution",
    "Thandi chai dobara garam karne ka faisla",
    "Chai ki aakhri sip par",
    "Guest poochay aur chai mile to",
    "Subah alarm band karke chai banana",
    "Chai ka cup haath mein ho to",
    "Ek cup chai ke naam par",
    "Chai pe discussion shuru ho jaye to",
    "Student ki productivity ka raaz",
    "Abu ki chai aur unka mood",
    "Ammi ki chai ka standard",
    "Dost bole bas aik cup aur",
    "Chai wale se udhaar ka rishta",
    "Road trip mein chai ka dhaba",
    "Winter mein chai ki talab",
    "Summer mein bhi chai peene wale",
    "Chai thandi ho jaye to"
]
CHAI_PUNCHLINES = [
    "ghar ka har masla temporary pause par chala jata hai. ☕",
    "lagta hai zindagi ne loading screen laga di hai. 😭",
    "budget kam ho sakta hai, chai ka standard nahi. 😂",
    "phir discussion ka end kabhi nahi aata. 🇵🇰",
    "banda apni tension ko biscuit mein dip kar deta hai. 🍪",
    "yeh beverage nahi, emotional support system hai. ❤️",
    "aur phir cup khali, lekin guftagu full rehti hai. 😅",
    "samajh lo aaj ka din officially start ho gaya. 🌞",
    "har sip ke saath confidence do percent barhta hai. 💪",
    "chai khatam hoti hai, mashwaray nahi. 🤝",
    "phir banda kehta hai: bas ab aik last cup. 😂",
    "yeh woh investment hai jiska return sukoon hota hai. ☕",
    "aur biscuit ko lagta hai uski zindagi ka maqsad mil gaya. 🍪",
    "ghar walay samajhte hain kaam ho raha hai, asal mein chai break hai. 😭",
    "phir mobile bhi side par aur duniya bhi mute. 🔕",
    "aisi meeting ko koi cancel nahi karta. 😎",
    "cup chhota ho sakta hai, umeedein nahi. 😂",
    "phir neend bhi kehti hai: main baad mein aati hoon. 🌙",
    "yeh Pakistani calendar ka unofficial national event hai. 🇵🇰",
    "aur har sip ke saath aik naya plan paida hota hai. 📝",
    "chai ka bill chhota, dosti ka discussion lamba. 🤣",
    "phir har banda apne aap ko philosopher samajhta hai. 🧠",
    "bas isi ko kehte hain desi therapy. ☕",
    "cup rakhte hi koi kehta hai: aik aur bana do. 😭",
    "aur ghar mein sab se pehle kettle ki attendance lagti hai. 🔔",
    "phir biscuit ki custody par family meeting hoti hai. 🍪",
    "chai ka rang dekh kar mood ka forecast mil jata hai. 🌦️",
    "yeh woh luxury hai jo har gali mein mil jati hai. ❤️",
    "aur phir diet kal se shuru karne ka wada hota hai. 😂",
    "chai ke baghair plan bhi draft mein rehta hai. 📄",
    "phir waqt ka pata nahi chalta, sirf cup count hota hai. ⏰",
    "ek cup se shuru hota hai aur flask par khatam. 😅",
    "chai wale bhai ko hamari routine hum se zyada yaad hai. 🤝",
    "phir har tension ko kehte hain: pehle chai peete hain. ☕",
    "yeh cup nahi, ghar ki peace treaty hai. 🕊️",
    "aur phir kisi ko yaad aata hai ke cheeni khatam hai. 💀",
    "chai ki khushboo se hi attendance lag jati hai. 😄",
    "phir dost ki gossip ko bhi proper fuel milta hai. 🔥",
    "aur cup dhone ki duty kisi aur ke naam ho jati hai. 😂",
    "bas phir productivity ka screenshot le lena. 📸"
]
ROAST_SETUPS = [
    "Bro, tera confidence dekh kar",
    "Yaar, teri planning itni",
    "Teri speed dekh kar",
    "Tu group chat mein aise",
    "Bhai, tera logic",
    "Teri timing",
    "Tu itna confused",
    "Tera fashion sense",
    "Teri memory",
    "Tu jab advice deta hai",
    "Teri online presence",
    "Bhai, tera comeback",
    "Tu kaam shuru karta hai to",
    "Teri punctuality",
    "Tu itna chill rehta hai",
    "Tera phone bhi",
    "Teri profile picture",
    "Tu jab serious hota hai",
    "Tera network",
    "Teri motivation",
    "Tu itni der se reply karta hai",
    "Tera budget",
    "Tu har baat par",
    "Teri multitasking",
    "Tera alarm",
    "Tu jab secret rakhta hai",
    "Teri search history",
    "Tu gym ka naam sun kar",
    "Tera attitude",
    "Tu jab shortcut leta hai"
]
ROAST_PUNCHLINES = [
    "Google Maps bhi route poochna shuru kar deta hai. 💀",
    "calendar ne tujhe optional event bana diya hai. 😂",
    "loading screen bhi tujhe dekh kar fast lagti hai. 😭",
    "notification aati hai, phir sab poochte hain kis baat ki. 🤣",
    "calculator ne resignation draft kar liya hai. 🧮",
    "clock bhi tere liye flexible hours rakhti hai. ⏰",
    "ke GPS bhi tujhe locate karne se inkaar kar de. 📍",
    "mirror roz naya software update maangta hai. 😅",
    "RAM se zyada teri yaadon mein buffering hai. 💀",
    "to problem khud help maangne lagti hai. 😂",
    "online hoti hai, magar signal personality ka nahi aata. 📶",
    "sun kar punchline khud hi ghar chali jati hai. 🥲",
    "to task list khud ko complete mark kar leti hai. 📝",
    "ke ghari ne bhi tujhe late fee bhejni shuru kar di. 😭",
    "ke tension bhi kehti hai mujhe involve mat karo. 😎",
    "battery saver mode mein rehta hai. 🔋",
    "camera kholte hi auto-focus confused ho jata hai. 📸",
    "to serious word dictionary mein check karna padta hai. 😂",
    "Wi-Fi se pehle teri baat disconnect ho jati hai. 📡",
    "Monday bhi tujhe dekh kar motivated feel karta hai. 💪",
    "to reply aane tak season change ho jata hai. 🍂",
    "to calculator bhi kehta hai: bhai rehne de. 💸",
    "to har topic ka remote tere paas hota hai. 📺",
    "dekh kar task manager bhi hang ho jata hai. 🖥️",
    "bajta hai aur tu usay motivational ringtone samajhta hai. 🔔",
    "to secret khud public announcement ban jata hai. 📢",
    "dekh kar browser bhi incognito mode suggest karta hai. 🤐",
    "to dumbbell khud hi wapas rack par chala jata hai. 🏋️",
    "itna high hai ke reality ne block kar diya. 😭",
    "leta hai aur shortcut bhi lamba route ban jata hai. 🛣️",
    "ke destination se pehle tu khud bhatak jata hai. 😂",
    "to dictionary mein 'kal' ka matlab tera naam likha hai. 📖",
    "dekh kar patience ne bhi leave apply kar di. 🏖️",
    "ke tera plan sun kar backup plan bhi backup maangta hai. 🔁",
    "to group chat ka typing indicator bhi thak jata hai. 💬",
    "ke autocorrect bhi tujhe correct karne se thak gaya. 📱",
    "to common sense airplane mode par chali jati hai. ✈️",
    "ke tera shadow bhi kabhi kabhi distance rakhta hai. 😭",
    "to Wi-Fi password bhi tujhe dekh kar change ho jata hai. 🔐",
    "ke reality check tujhe monthly subscription par chahiye. 😂"
]

CHAI_JOKES = tuple(f"{setup} — {punchline}" for setup in CHAI_SETUPS for punchline in CHAI_PUNCHLINES)
FRIEND_ROASTS = tuple(f"{setup} {punchline}" for setup in ROAST_SETUPS for punchline in ROAST_PUNCHLINES)

if len(CHAI_JOKES) != 1200 or len(set(CHAI_JOKES)) != 1200:
    raise RuntimeError("Chai comedy bank must contain exactly 1,200 unique entries.")
if len(FRIEND_ROASTS) != 1200 or len(set(FRIEND_ROASTS)) != 1200:
    raise RuntimeError("Friend roast bank must contain exactly 1,200 unique entries.")

_recent_chai: deque[str] = deque(maxlen=100)
_recent_roasts: deque[str] = deque(maxlen=100)

def _pick(bank: tuple[str, ...], recent: deque[str]) -> str:
    available = [line for line in bank if line not in recent]
    if not available:
        recent.clear()
        available = list(bank)
    choice = random.choice(available)
    recent.append(choice)
    return choice

def pick_chai_joke() -> str:
    """Return a random chai joke without repeating the last 100 picks."""
    return _pick(CHAI_JOKES, _recent_chai)

def pick_friend_roast() -> str:
    """Return a random friendly roast without repeating the last 100 picks."""
    return _pick(FRIEND_ROASTS, _recent_roasts)
