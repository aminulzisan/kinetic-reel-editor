"""What spoken ideas look like on screen. Bangla and English (plus common Hindi). Extend freely: regex -> prop."""
import re, unicodedata
nfc = lambda x: unicodedata.normalize("NFC", x)  # Bangla letters such as "y" with a dot exist in two encodings
PROPS = [("cooler", r"\bcoolers?\b|ice ?box|কুলার"), ("ice", r"\bice\b|frozen|freez|বরফ|बर्फ"), ("burger", r"\bfood\b|burger|snacks?\b|\bmeals?\b|lunch|restaurant|খাবার|বার্গার|রেস্টুরেন্ট|खाना"), ("camera", r"\bcameras?\b|photo(?:s|graph\w*)?\b|filming|shoot(?:ing)?\b|ক্যামেরা|ফটো"), ("folder", r"\bfolders?\b|\bfiles?\b|documents?|organi[sz]e|ফোল্ডার|ফাইল"), ("keyboard", r"shortcuts?|keyboard|typing|শর্টকাট|কিবোর্ড"), ("hourglass", r"সময় নষ্ট|নষ্ট হ|দেরি|waste|too late|procrastinat|running out"), ("clock", r"সময়|ঘণ্টা|মিনিট|\btime\b|\bhours?\b|minutes?|deadline|समय"), ("calendar", r"দিন\b|সপ্তাহ|মাস(?![্া])|বছর|তারিখ|\bdays?\b|weeks?|months?|years?|schedule|दिन|साल"),
 ("coins", r"সঞ্চয়|ইনভেস্ট|বিনিয়োগ|saving|invest|interest"), ("cash", r"টাকা|আয়\b|ইনকাম|কামা|money|\bcash|income|earn|salary|profit|revenue|dollars?|price|पैसा|पैसे"), ("gradcap", r"গ্র্যাজু|ইউনিভার্সিটি|বিশ্ববিদ্যালয়|ডিগ্রি|স্টুডেন্ট|শিক্ষার্থী|university|degree|college|students?|graduat|scholarship"), ("books", r"শেখা|শিখ|শেখো|\bবই|কোর্স|পড়াশোনা|পড়তে|learn|study|\bbooks?|course|lesson|exam|skill"),
 ("mic", r"কথা বল|ইংলিশ|স্পিকিং|speak|\btalk|voice|podcast|english"), ("headset", r"কনভার|সাপোর্ট|শোন|support|conversation|customer service|listen"), ("laptop", r"মিটিং|অনলাইন|কম্পিউটার|ল্যাপটপ|ওয়েবসাইট|সফটওয়্যার|ফ্রিল্যান্স|website|laptop|computer|software|online|\bcode|meeting|\bapp\b|freelanc|\bai\b"), ("chat", r"চ্যাট|মেসেজ|ইনবক্স|কমেন্ট|message|\bchat|comment|inbox|\bdm\b|whatsapp|reply"),
 ("shop", r"দোকান|মার্কেট|প্রোডাক্ট|\bshop|store|market|retail|product"), ("globe", r"ইন্টারন্যাশনাল|বিশ্ব|বিদেশ|\bworld|international|global|abroad"), ("briefcase", r"বিজনেস|ব্যবসা|এজেন্সি|কোম্পানি|চাকরি|ক্লায়েন্ট|business|agency|company|\bjobs?\b|clients?|office|career"),
 ("chartdown", r"পিছিয়ে|কমে যা|লস\b|ক্ষতি|\bloss|decline|\bdrop|behind|decreas|losing"), ("chart", r"বৃদ্ধি|বাড়ে|বাড়া|সেলস|growth|increas|\bsales|results?|improve"), ("rocket", r"শুরু|স্টার্ট|দ্রুত|launch|\bstart|\bgrow\b|faster?|boost|scale|\bspeed"), ("trophy", r"সফল|জিত|সাফল্য|গেম|success|\bwin|\bbest\b|award|champion"),
 ("target", r"লক্ষ্য|টার্গেট|কনভিন্স|\bgoals?|target|\baim\b|focus|convince|strategy"), ("shield", r"নিরাপ|গ্যারান্টি|বিশ্বাস|\bsafe|secure|guarantee|\btrust|protect"), ("lock", r"সিক্রেট|গোপন|secret|\block|password|private"), ("bulb", r"আইডিয়া|বুদ্ধি|টিপস?|সমাধান|\bideas?|\btips?\b|think|creativ|solution|trick"),
 ("magnifier", r"খুঁজ|রিসার্চ|search|\bfind|research|analy|discover"), ("plane", r"ফ্লাইট|ভ্রমণ|ট্রাভেল|flight|travel|\btrip|\btour"), ("passport", r"ভিসা|পাসপোর্ট|\bvisa|passport|immigration"), ("house", r"বাড়ি|\bবাসা|ফ্ল্যাট|\bhome|house|property|\brent|apartment"), ("bell", r"সাবস্ক্রাইব|ফলো|subscribe|notification|reminder|follow")]
def rx(r):
    """word edges that also work in Bangla: \\b treats vowel signs as punctuation, so "month" would match inside "must" """
    r = nfc(r); B = "\u0980-\u09ff"; r = re.sub(rf"([{B}])\\b", rf"\1(?![{B}])", r); return re.compile(re.sub(rf"\\b([{B}])", rf"(?<![{B}])\1", r), re.I)
PROPS = [(p, rx(r)) for p, r in PROPS]
SWAP = {"cash": ["coins", "chart"], "coins": ["cash"], "calendar": ["clock"], "clock": ["hourglass", "calendar"], "briefcase": ["laptop", "chart"], "mic": ["headset", "chat"], "chat": ["headset"], "books": ["gradcap", "bulb"], "gradcap": ["books"], "target": ["trophy"], "trophy": ["target", "rocket"], "laptop": ["globe", "briefcase"], "chart": ["rocket"], "rocket": ["chart"], "shop": ["briefcase"], "globe": ["plane"], "shield": ["lock"], "lock": ["shield"], "bulb": ["magnifier"], "magnifier": ["bulb"]}
COUNTRIES = {"Bangladesh": "বাংলাদেশ|bangladesh", "India": r"ভারত|ইন্ডিয়া|\bindia\b", "Malaysia": "মালয়েশিয়া|malaysia", "United Kingdom": r"ইউকে|লন্ডন|যুক্তরাজ্য|\buk\b|united kingdom|england|london", "United States of America": r"আমেরিকা|যুক্তরাষ্ট্র|ইউএসএ|america|\busa\b|united states|new york", "Canada": "কানাডা|canada", "Australia": "অস্ট্রেলিয়া|australia", "Germany": "জার্মানি|germany", "France": "ফ্রান্স|france|paris", "Italy": "ইতালি|italy", "Spain": "স্পেন|spain", "Japan": "জাপান|japan|tokyo", "South Korea": "কোরিয়া|korea", "China": r"চীন|চায়না|\bchina\b", "United Arab Emirates": r"দুবাই|dubai|\buae\b|emirates", "Saudi Arabia": "সৌদি|saudi", "Qatar": "কাতার|qatar", "Singapore": "সিঙ্গাপুর|singapore", "Turkey": r"তুরস্ক|\bturkey\b|türkiye", "Pakistan": "পাকিস্তান|pakistan", "Nepal": "নেপাল|nepal", "Thailand": "থাইল্যান্ড|thailand", "Indonesia": "ইন্দোনেশিয়া|indonesia", "Brazil": "ব্রাজিল|brazil", "Finland": "ফিনল্যান্ড|finland", "Sweden": "সুইডেন|sweden"}
COUNTRIES = {k: rx(v) for k, v in COUNTRIES.items()}
HOME = {"bn": "Bangladesh", "hi": "India", "en": None, "es": "Spain", "ja": "Japan", "ko": "South Korea", "de": "Germany", "fr": "France", "it": "Italy", "pt": "Brazil", "tr": "Turkey", "id": "Indonesia", "th": "Thailand", "ur": "Pakistan"}
BIG = rx(r"^(কোটি|লাখ|লক্ষ|হাজার|মিলিয়ন|বিলিয়ন|million|billion|thousand|hundreds?|[0-9০-৯][0-9০-৯,.]*%?)$")
NEG = rx(r"^(না|নেই|নাই|নয়|ব্যর্থ|বাদ|ভুল|নষ্ট|হতো না|never|not|no|don'?t|can'?t|won'?t|isn'?t|wrong|fail\w*|stop|lost|lose|losing|worst|mistake\w*|नहीं|मत|गलत)$")
SHOCK = rx(r"ব্যর্থ|বাদ|ভুল|কখনো|কখনোই|ধ্বংস|মাস্ট|never|wrong|fail|stop|must|worst|dead|zero|nothing|mistake|warning|shock|secret")
CTA = rx(r"কমেন্ট|মেসেজ|ইনবক্স|অর্ডার|\bলিংক|ফলো|সাবস্ক্রাইব|যোগাযোগ|comment|\border|\bdm\b|\blink|click|subscribe|follow|contact|call us|sign up|book now")
CONJ = set(nfc("কিন্তু বাট যদি তাহলে তাই এবং আর বা অথবা কারণ যেমন মানে but if so and or because then when while which that however").split())
# finite verbs: Bangla and Hindi sentences end on them, so a phrase should too
ENDV = rx(r"^(করি|বলি|করেন|বলেন|চালান|পারেন|পারি|পারে|পারবেন|পারবে|পারতাম|দেন|দেই|দেয়|আছেন|আছে|আছি|চান|চাই|চায়|হবে|হয়|হয়েছে|হইত|হতো|হচ্ছে|করেছেন|করেছি|করেছে|আসবে|আসবেন|যাবে|যাবেন|যায়|নেয়|নেন|জানেন|জানি|থাকে|থাকেন|করছে|করছেন|করছি|করবেন|করবে|করব|করুন|নিন|দিন|ছিল|है|हैं|था|थे|करें|करो)$")
TURN = rx(r"তাহলে|কিন্তু|\bবাট\b|মাস্ট|সমাধান|\bbut\b|\bso\b|solution|instead|that'?s why|here'?s how|\bmust\b")
STOP = set(nfc("""আমি আমার আমরা আমাদের আপনি আপনার আপনারা আপনাকে তুমি তোমার তারা তাদের তাদেরকে সে তার এই এটা এটি সেই ওই যে যা কি কী কেন কেমন এক একটা একটি কোন কোনো এর এবং আর বা অথবা যদি তাহলে তাই কিন্তু বাট জন্য সাথে থেকে করে করি করেন করছি করছে করেছে করেছেন করার করতে হয় হবে হতো হইত হয়েছে আছে আছেন ছিল দিয়ে দেন দেয় নিয়ে মাধ্যমে অনেক খুব শুধু শুধুমাত্র দেখেন সব এখন এখনও আবার মানে মত মতো পারেন পারি পারে পারতাম চান চাই এস এম ইজ বলি বলেন বলতে বলার সামনে পথে কাজ বাই
the a an of to in on at for with from by is are was were be been am it its this that these those i you he she we they my your his her our their me him them us and or but if so because as then than when while do does did have has had will would can could should may might just very really also not no don't get got go going there here what which who how why about into up down out over again all any some more most much many one like know think want need let's i'm you're it's that's say said""").split())
def is_stop(w): return re.sub(r"[^\w\u0980-\u09ff']+", "", w.lower()) in STOP

# ---------- numbers said as words -> digits ----------
_BN = nfc("""শূন্য এক দুই তিন চার পাঁচ ছয় সাত আট নয় দশ এগারো বারো তেরো চৌদ্দ পনেরো ষোলো সতেরো আঠারো উনিশ বিশ একুশ বাইশ তেইশ চব্বিশ পঁচিশ ছাব্বিশ সাতাশ আটাশ ঊনত্রিশ ত্রিশ একত্রিশ বত্রিশ তেত্রিশ চৌত্রিশ পঁয়ত্রিশ ছত্রিশ সাঁইত্রিশ আটত্রিশ ঊনচল্লিশ চল্লিশ একচল্লিশ বিয়াল্লিশ তেতাল্লিশ চুয়াল্লিশ পঁয়তাল্লিশ ছেচল্লিশ সাতচল্লিশ আটচল্লিশ ঊনপঞ্চাশ পঞ্চাশ একান্ন বায়ান্ন তিপ্পান্ন চুয়ান্ন পঞ্চান্ন ছাপ্পান্ন সাতান্ন আটান্ন ঊনষাট ষাট একষট্টি বাষট্টি তেষট্টি চৌষট্টি পঁয়ষট্টি ছেষট্টি সাতষট্টি আটষট্টি ঊনসত্তর সত্তর একাত্তর বাহাত্তর তিয়াত্তর চুয়াত্তর পঁচাত্তর ছিয়াত্তর সাতাত্তর আটাত্তর ঊনআশি আশি একাশি বিরাশি তিরাশি চুরাশি পঁচাশি ছিয়াশি সাতাশি আটাশি ঊননব্বই নব্বই একানব্বই বিরানব্বই তিরানব্বই চুরানব্বই পঁচানব্বই ছিয়ানব্বই সাতানব্বই আটানব্বই নিরানব্বই""").split()
_EN = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}; _EN.update({w: (i + 2) * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())})
NUM = {**{w: i for i, w in enumerate(_BN)}, **{nfc(k): v for k, v in {"ছয়": 6, "নয়": 9, "পঁচিশ": 25, "উনত্রিশ": 29, "বত্রিশ": 32, "পঁয়ত্রিশ": 35, "নাইন্টি": 90, "নাইন্ট": 90, "নাইনটি": 90, "ফিফটি": 50, "হান্ড্রেড": 100}.items()}, **_EN}
def bn_digits(s): return "".join(chr(0x9e6 + int(c)) if c.isdigit() else c for c in s)
def digits(words):
    """[{w,s,e}] with spoken numbers joined into digits: years, percentages, and numbers of two digits or more"""
    out = []; i = 0; key = lambda k: words[k]["w"].strip(" ,.;:।!?").lower() if k < len(words) else ""
    while i < len(words):
        v = None; n = 0; bn = bool(re.search("[\u0980-\u09ff]", key(i)))
        if key(i) in NUM:
            v = NUM[key(i)]; n = 1
            if v and v % 10 == 0 and v >= 20 and not bn and key(i + 1) in NUM and NUM[key(i + 1)] < 10: v += NUM[key(i + 1)]; n = 2
            if key(i + n) in ("হাজার", "thousand"):
                v *= 1000; n += 1
                if key(i + n) in NUM: v += NUM[key(i + n)]; n += 1
            elif key(i + n) in ("hundred", "শো", "শত"): v *= 100; n += 1
            elif not bn and v in (19, 20) and key(i + n) in NUM and NUM[key(i + n)] >= 10: v = v * 100 + NUM[key(i + n)]; n += 1
        pc = re.match(r"(পার্?সেন্ট|শতাংশ|percent)", key(i + n)) if v is not None else None
        if v is not None and (pc or v >= 10):
            n += bool(pc); t = str(v) + ("%" if pc else ""); out.append({"w": bn_digits(t) if bn else t, "s": words[i]["s"], "e": words[i + n - 1]["e"], **({"cut": True} if words[i + n - 1].get("cut") else {})}); i += n
        else: out.append(dict(words[i])); i += 1
    return out
