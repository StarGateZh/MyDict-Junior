#!/usr/bin/env python3
"""1990s Fuzhou Junior High English Review Navigator (for the 1977-born cohort).

Covers the 6 core stages from old PEP Junior English (1985/1990, 'This is a pen')
through JEFC ('Li Lei & Han Meimei') and NCE 1 essentials, bridging textbook basics
to modern daily & workplace/digital meanings.
"""

from __future__ import annotations

from typing import Any

UNITS: list[dict[str, Any]] = [
    {
        "id": "u1",
        "step": "第 1 关",
        "eraTag": "1990 初一上 · 启蒙破冰",
        "title": "教室与第一句话：This is a pen.",
        "subtitle": "重拾 26 个字母读音、不定冠词 a/an、指示代词 this/that 与最核心的 be 动词（am / is / are）。",
        "memoryHook": "还记得当年开学第一周，全班齐声朗读 “What's this in English? It's a pen.” 吗？把这关打牢，英语句子的主心骨（主语 + be + 表语）就稳了。",
        "grammar": [
            {
                "title": "1. be 动词口诀（am / is / are）",
                "plainRule": "我 (I) 用 am，你 (you) 用 are，is 连着他 (he) / 她 (she) / 它 (it)；凡是复数（we / they / two pens）全用 are。",
                "patterns": [
                    "肯定句：This is a pen. / I am a student.",
                    "否定句：be 后面直接加 not → This is not (isn't) a book.",
                    "疑问句：把 be 提前到句首 → Is this your ruler? — Yes, it is. / No, it isn't.",
                ],
                "pitfall": "容易忘记把 am / is / are 提前提问，切忌说出 “This is your pen?” 这种中文语序。",
            },
            {
                "title": "2. 冠词 a / an / the 与 this / that",
                "plainRule": "泛指「一个」看读音开头：元音音素开头用 an（an apple, an egg, an hour），辅音开头用 a（a pen, a ruler）；特指双方都知道的那个用 the；近处用 this（这个），远处用 that（那个）。",
                "patterns": [
                    "What's this in English? — It's a map / an orange.",
                    "Look at the blackboard, please.",
                ],
                "pitfall": "university 虽然字母 u 开头，但读 /ju:/（辅音 /j/ 开头），所以是 a university，不是 an。",
            },
            {
                "title": "3. 元音字母发音小口诀（A / E / I / O / U）",
                "plainRule": "在开音节（词尾有不发音的 e，如 name, bike, home）里通常读字母本身音；在闭音节（夹在辅音中间，如 pen, map, desk, bus）里读短音。",
                "patterns": [
                    "a: name /ei/ vs map /æ/ | e: he /i:/ vs pen /e/",
                    "i: bike /ai/ vs sit /i/ | o: go /əu/ vs box /ɔ/ | u: use /ju:/ vs bus /ʌ/",
                ],
                "pitfall": "把长短音分清（如 sit 短促 vs seat 拉长），读单词就不容易卡壳。",
            },
        ],
        "words": [
            {"word": "pen", "pos": "n.", "old_meaning": "钢笔", "new_meaning": "手写笔 / 触控笔（stylus pen）", "mnemonic": "1990 年初一学的第一样东西就是这支钢笔", "example": "This is a pen. What's that? It's a pencil.", "tags": "初一复习, 教室"},
            {"word": "book", "pos": "n./v.", "old_meaning": "书、课本", "new_meaning": "预订（机票、酒店：book a room）", "mnemonic": "以前是翻开的书本，现在手机上订车订房点 Book 就是把名字写进预约簿", "example": "Open your books and turn to Page 1.", "tags": "初一复习, 日常"},
            {"word": "desk", "pos": "n.", "old_meaning": "课桌、书桌", "new_meaning": "办公桌 / 服务台（help desk）", "mnemonic": "从教室木头课桌变成公司办公桌和客服台", "example": "There is an English book on the desk.", "tags": "初一复习, 教室"},
            {"word": "map", "pos": "n./v.", "old_meaning": "地图", "new_meaning": "导航路线图 / 思维导图（mind map）、数据映射", "mnemonic": "当年墙上挂中国地图，现在手机高德地图也是 map", "example": "This is a map of China.", "tags": "初一复习, 教室"},
            {"word": "ruler", "pos": "n.", "old_meaning": "直尺", "new_meaning": "规则制定者 / 标尺", "mnemonic": "尺子（rule + -er）用来量长短、定规矩", "example": "May I borrow your ruler, please?", "tags": "初一复习, 教室"},
            {"word": "blackboard", "pos": "n.", "old_meaning": "黑板（black + board）", "new_meaning": "白板 / 电子白板（whiteboard）", "mnemonic": "black（黑）+ board（木板）合成词，一眼就能拆开记住", "example": "Please look at the blackboard.", "tags": "初一复习, 教室"},
            {"word": "teacher", "pos": "n.", "old_meaning": "老师、教师", "new_meaning": "导师 / 教练", "mnemonic": "teach（教）+ -er（人）= 教书的人", "example": "Good morning, teacher! Good morning, class!", "tags": "初一复习, 教室"},
            {"word": "student", "pos": "n.", "old_meaning": "学生", "new_meaning": "学员 / 终生学习者", "mnemonic": "教室里坐着读书的你我，当年课本写的是 I am a middle school student.", "example": "We are middle school students.", "tags": "初一复习, 教室"},
            {"word": "english", "pos": "n./adj.", "old_meaning": "英语、英国的", "new_meaning": "英文界面 / 英语沟通", "mnemonic": "in English 表示“用英语怎么说”", "example": "What's this in English? It's a clock.", "tags": "初一复习, 高频"},
            {"word": "stand", "pos": "v./n.", "old_meaning": "站立（Stand up!）", "new_meaning": "代表（stand for）/ 摊位 / 立场", "mnemonic": "上课班长喊 Stand up（起立）→ 站着表态就是立场", "example": "Stand up, please. Sit down, please.", "tags": "初一复习, 动词"},
            {"word": "open", "pos": "v./adj.", "old_meaning": "打开（书/门窗）", "new_meaning": "营业中 / 开源开放的（open source）", "mnemonic": "早读老师喊 Open your books → 电脑点打开文件也是 Open", "example": "Open the window and air the room.", "tags": "初一复习, 动词"},
            {"word": "close", "pos": "v./adj.", "old_meaning": "关上（门/书）", "new_meaning": "亲近的（close friend）/ 关闭弹窗（Close）", "mnemonic": "合上书本距离就近，所以作形容词还是“亲密”", "example": "Close the door, please.", "tags": "初一复习, 动词"},
        ],
        "sentences": [
            {"en": "Good morning, class! — Good morning, Miss Gao!", "zh": "同学们早上好！——高老师早上好！", "note": "当年每节英语课开场的标准礼貌问候。"},
            {"en": "What's this in English? — It's a pen.", "zh": "这个用英语怎么说？——这是一支钢笔。", "note": "What's = What is；用某门语言固定用介词 in。"},
            {"en": "Is that your English book? — Yes, it is. / No, it isn't.", "zh": "那是你的英语书吗？——是的，它是。/ 不，不是。", "note": "指示代词 this / that 提问，回答一律用 it 代替。"},
            {"en": "Stand up and read after me, please.", "zh": "请起立跟我读。", "note": "祈使句直接用动词原形开头，加 please 更客气。"},
        ],
        "quiz": [
            {"prompt": "— What's this in English? — It's ___ apple.", "options": ["an", "a", "the"], "answer": 0, "explain": "apple 以元音音素 /æ/ 开头，泛指一个苹果要用 an。"},
            {"prompt": "把句子 “This is my ruler.” 变成一般疑问句，正确的是：", "options": ["Is this your ruler?", "This is your ruler?", "Does this your ruler?"], "answer": 0, "explain": "含 be 动词的句子变疑问，只需把 is 提前到句首，my 相应换成 your。"},
            {"prompt": "英语中表示「用英语」的正确搭配是：", "options": ["in English", "with English", "by English"], "answer": 0, "explain": "表示使用某种语言，固定用介词 in（如 speak in English / in Chinese）。"},
        ],
    },
    {
        "id": "u2",
        "step": "第 2 关",
        "eraTag": "1990 初一下 · 人称与生活",
        "title": "问候、代词与单复数：How are you?",
        "subtitle": "厘清最容易混的「我/你/他」主格、宾格、所有格，以及名词单复数、时间与礼貌寒暄。",
        "memoryHook": "当年 JEFC 里最经典的对白：“How are you? — Fine, thank you. And you? — I'm fine, too.” 这关彻底解决 he/his/him 傻傻分不清的老毛病。",
        "grammar": [
            {
                "title": "1. 人称代词三兄弟：主格 / 宾格 / 形容词性物主代词",
                "plainRule": "动词前作主角用主格（I, you, he, she, we, they）；动词或介词后面接宾格（me, you, him, her, us, them）；后面还要跟名词时用物主代词（my, your, his, her, our, their）。",
                "patterns": [
                    "I (主格) like her (宾格). / Help me (宾格), please.",
                    "This is my (物主代词) phone. That book is his (名词性：他的书).",
                ],
                "pitfall": "口语常错说 “Tell he” 或 “Give I”，动词 tell/give 后面一定要跟宾格 him / me。",
            },
            {
                "title": "2. 名词单复数变化 4 条基本规律",
                "plainRule": "一般直接加 -s（pens, books）；以 s/x/sh/ch 结尾加 -es（buses, boxes, watches）；辅音+y 结尾变 y 为 i 加 -es（family→families）；少数不规则需牢记（man→men, child→children）。",
                "patterns": [
                    "one bus → two buses | one box → three boxes",
                    "one family → many families | a child → two children",
                ],
                "pitfall": "boy 是元音 o+y 结尾，所以直接加 s（boys），不变成 ies。",
            },
            {
                "title": "3. 客气求助与自我介绍",
                "plainRule": "麻烦别人先说 Excuse me（打扰了）；真做错了才说 I'm sorry；见面问好 Nice to meet you!（很高兴见到你）。",
                "patterns": [
                    "Excuse me, where is the bus stop?",
                    "How old are you? — I am forty-nine.",
                ],
                "pitfall": "问路前说 I'm sorry 会让老外以为你撞到他了，问路/借东西要用 Excuse me。",
            },
        ],
        "words": [
            {"word": "friend", "pos": "n.", "old_meaning": "朋友", "new_meaning": "微信好友 / 朋友圈（Moments / add a friend）", "mnemonic": "字母记忆：f-r-i + end，真朋友在一起直到最后 (end)", "example": "Li Lei is my good friend.", "tags": "初一复习, 人物"},
            {"word": "family", "pos": "n.", "old_meaning": "家庭、家人", "new_meaning": "产品系列 / 同源字族（word family）", "mnemonic": "经典拆词：Father And Mother, I Love You = FAMILY", "example": "There are three people in my family.", "tags": "初一复习, 人物"},
            {"word": "name", "pos": "n./v.", "old_meaning": "名字、姓名", "new_meaning": "用户名（username）/ 命名", "mnemonic": "当年第一句自我介绍 My name is...", "example": "What's your name? My name is Han Meimei.", "tags": "初一复习, 高频"},
            {"word": "number", "pos": "n.", "old_meaning": "数字、号码", "new_meaning": "手机号（phone number）/ 编号（ID number）", "mnemonic": "门牌号、电话号、订单号全是 number（缩写 No.）", "example": "What's your phone number?", "tags": "初一复习, 数字"},
            {"word": "morning", "pos": "n.", "old_meaning": "早晨、上午", "new_meaning": "早班 / 晨会（morning meeting）", "mnemonic": "in the morning（在上午），固定搭配", "example": "We read English every morning.", "tags": "初一复习, 时间"},
            {"word": "today", "pos": "adv./n.", "old_meaning": "今天", "new_meaning": "今日待办（Due Today）", "mnemonic": "to + day 就在这一天 → 今天", "example": "How is the weather today?", "tags": "初一复习, 时间"},
            {"word": "box", "pos": "n.", "old_meaning": "盒子、箱子", "new_meaning": "收件箱（inbox）/ 复选框（checkbox）/ 机顶盒", "mnemonic": "以 x 结尾，复数是 boxes；快递箱、邮箱、勾选框全叫 box", "example": "Put the two boxes on the table.", "tags": "初一复习, 名词"},
            {"word": "watch", "pos": "n./v.", "old_meaning": "手表；观看（电视/比赛）", "new_meaning": "智能手表 / 关注订阅（watch list）", "mnemonic": "盯着看时间的东西就是手表，看电视也是 watch TV", "example": "I often watch the news in the evening.", "tags": "初一复习, 动词"},
            {"word": "sorry", "pos": "adj.", "old_meaning": "对不起的、抱歉的", "new_meaning": "抱歉没听清（Sorry?）/ 遗憾", "mnemonic": "没听懂对方说什么时，升调说一句 Sorry? 对方就会再说一遍", "example": "I'm sorry I'm late.", "tags": "初一复习, 口语"},
            {"word": "please", "pos": "adv./v.", "old_meaning": "请", "new_meaning": "请确认 / 使满意", "mnemonic": "英语句首或句末加上 please，立刻变得礼貌地道", "example": "Have a seat, please.", "tags": "初一复习, 口语"},
        ],
        "sentences": [
            {"en": "How are you? — I'm fine, thank you. And you?", "zh": "你好吗？——我很好，谢谢。你呢？", "note": "全中国最出名的英语对话，现实中也可答 Not bad / Pretty good。"},
            {"en": "Excuse me, could you tell me the way to the station?", "zh": "打扰一下，您能告诉我去车站怎么走吗？", "note": "ask/tell 后面的「我」要用宾格 me，不能用 I。"},
            {"en": "These are her books. Please pass them to her.", "zh": "这些是她的书。请把它们递给她。", "note": "前面 her books 是物主代词，后面 pass them to her 是宾格。"},
            {"en": "Nice to meet you! — Nice to meet you, too.", "zh": "很高兴认识你！——我也很高兴认识你。", "note": "初次见面常用 greet，再次见面常用 Nice to see you again。"},
        ],
        "quiz": [
            {"prompt": "Please give ___ the map on the desk.", "options": ["me", "I", "my"], "answer": 0, "explain": "give 是动词，后面接人称代词宾格 me（给我）。"},
            {"prompt": "“两辆公交车” 对应的正确复数拼写是：", "options": ["two buses", "two bus", "two buss"], "answer": 0, "explain": "以 s 结尾的可数名词变复数要加 -es，即 buses。"},
            {"prompt": "路上向陌生人问路前，最礼貌的开场白是：", "options": ["Excuse me", "I'm sorry", "Thank you"], "answer": 0, "explain": "打扰别人开口问路、借过时用 Excuse me；I'm sorry 用于道歉。"},
        ],
    },
    {
        "id": "u3",
        "step": "第 3 关",
        "eraTag": "1991 初二上 · 动词骨架",
        "title": "每天的习惯：一般现在时与 in / on / at",
        "subtitle": "掌握英语使用率最高的一套时态——描述习惯、工作与日常事实，攻克三单 -s 与 do/does。",
        "memoryHook": "工作后发邮件、做自我介绍 70% 都在用一般现在时：“I live in Fuzhou. He works at a bank.” 只要把 he/she 后动词加 -s 养成习惯，开口准确率立刻翻倍。",
        "grammar": [
            {
                "title": "1. 一般现在时：第三人称单数要加 -s / -es",
                "plainRule": "主语是 I / you / we / they 时动词用原形；只要主语是「单个的他 / 她 / 它」（he, she, it, Li Lei, my father），动词词尾必须加 -s 或 -es（like→likes, go→goes, watch→watches, have→has）。",
                "patterns": [
                    "I live in Fuzhou. / He lives in Fuzhou too.",
                    "She goes to work by bus and reads books at night.",
                ],
                "pitfall": "口语最常漏掉 he/she 后面的 s（常说成 He work here），可以默念“三单尾巴要摇一摇 (-s)”。",
            },
            {
                "title": "2. 实义动词变否定和疑问：请出助动词 do / does",
                "plainRule": "普通动词不能直接加 not 或提前，必须请「助动词」帮忙：一般主语请 do（don't），三单主语请 does（doesn't）；而且一旦请出 does / doesn't，后面的动词必须立刻变回原形！",
                "patterns": [
                    "否定：I don't know. / He doesn't like coffee.（注意：like 还原！）",
                    "疑问：Do you speak English? / Does she live here?",
                ],
                "pitfall": "切忌写成 “Does she likes...?” 或 “He doesn't goes...”，记住「does 像磁铁把 s 吸走，后面动词恢复光杆原形」。",
            },
            {
                "title": "3. 时间介词口诀：in 年月季，on 某一天，at 具体点",
                "plainRule": "范围大的年、月、季节、早中晚用 in；具体到某一天或星期几用 on；精确到几点几分用 at。",
                "patterns": [
                    "in 1990 / in May / in the morning",
                    "on Monday / on May 1st | at 8:00 / at noon",
                ],
                "pitfall": "星期几前面千万别用 in，说「周一」一律用 on Monday。",
            },
        ],
        "words": [
            {"word": "live", "pos": "v./adj.", "old_meaning": "居住、生活", "new_meaning": "现场直播（live stream）/ 线上正式环境", "mnemonic": "从“住在福州（live in Fuzhou）”引申为“活生生的、现场直播的”", "example": "I have lived in Fuzhou for many years.", "tags": "初二复习, 高频"},
            {"word": "work", "pos": "v./n.", "old_meaning": "工作、劳动", "new_meaning": "运转、起作用（It works!）/ 作品", "mnemonic": "代码跑通了老外不说 succeed，最常喊一句 It works!（它工作了！）", "example": "My computer works well after the update.", "tags": "初二复习, 职场"},
            {"word": "read", "pos": "v.", "old_meaning": "朗读、阅读", "new_meaning": "读取数据（read-only 只读）/ 已读", "mnemonic": "读书 read a book，电脑只读权限 read-only", "example": "I often read the morning news on my phone.", "tags": "初二复习, 高频"},
            {"word": "write", "pos": "v.", "old_meaning": "写字、写信", "new_meaning": "写代码 / 写入磁盘（read & write）", "mnemonic": "当年 write a letter（写信），如今 write an email / write code", "example": "Please write down your email address.", "tags": "初二复习, 高频"},
            {"word": "speak", "pos": "v.", "old_meaning": "说某种语言、讲话", "new_meaning": "发言 / 智能音箱（speaker）", "mnemonic": "说语言只用 speak（speak Chinese / English），不说 say English", "example": "Do you speak English? Just a little.", "tags": "初二复习, 高频"},
            {"word": "learn", "pos": "v.", "old_meaning": "学习、学会", "new_meaning": "机器学习（machine learning）/ 得知", "mnemonic": "学以致用：learn by doing（边做边学）", "example": "It is never too old to learn.", "tags": "初二复习, 高频"},
            {"word": "know", "pos": "v.", "old_meaning": "知道、认识", "new_meaning": "熟悉掌握 / 知识库（knowledge）", "mnemonic": "k 不发音，I don't know 是最常用的诚实回答", "example": "Do you know the answer to this question?", "tags": "初二复习, 高频"},
            {"word": "often", "pos": "adv.", "old_meaning": "经常、常常", "new_meaning": "高频、动不动", "mnemonic": "频率排排坐：always (100%) > usually > often > sometimes > never (0%)", "example": "We often go for a walk after dinner.", "tags": "初二复习, 频率"},
            {"word": "home", "pos": "n./adv.", "old_meaning": "家、回家（go home）", "new_meaning": "网站首页（Home）/ 主页键", "mnemonic": "浏览器左上角小房子图标就是 Home（回到首页）", "example": "Click the Home button to go back.", "tags": "初二复习, 常用"},
            {"word": "time", "pos": "n.", "old_meaning": "时间、次数", "new_meaning": "耗时 / 时代 / 定时器（timer）", "mnemonic": "What time is it? 问几点；three times 三次", "example": "Take your time, there is no hurry.", "tags": "初二复习, 高频"},
        ],
        "sentences": [
            {"en": "He lives in Fuzhou and works near West Lake.", "zh": "他住在福州，在西湖附近上班。", "note": "主语 He 是三单，live 和 work 都要加 -s。"},
            {"en": "She doesn't drink coffee, she prefers tea.", "zh": "她不喝咖啡，她更喜欢喝茶。", "note": "doesn't 后面 drink 用动词原形；prefers 加 -s。"},
            {"en": "We usually have English class at 8:00 on Monday morning.", "zh": "我们通常在周一早上八点上英语课。", "note": "at 8:00（具体时刻），on Monday morning（具体到某一天的早上）。"},
            {"en": "It works! Thank you for your help.", "zh": "搞定了（管用）！谢谢你的帮助。", "note": "日常沟通非常地道的一句话，修好设备或程序跑通都能说。"},
        ],
        "quiz": [
            {"prompt": "My brother ___ to work at eight o'clock every morning.", "options": ["goes", "go", "going"], "answer": 0, "explain": "主语 My brother 是第三人称单数，一般现在时下 go 要加 -es 变成 goes。"},
            {"prompt": "— ___ your father speak English? — No, he ___.", "options": ["Does / doesn't", "Do / don't", "Is / isn't"], "answer": 0, "explain": "speak 是实义动词，主语 your father 是三单，疑问用 Does，否定简答用 doesn't。"},
            {"prompt": "The meeting starts ___ 9:30 ___ Friday.", "options": ["at / on", "on / in", "in / at"], "answer": 0, "explain": "具体几点几分用 at，具体到星期几用 on。"},
        ],
    },
    {
        "id": "u4",
        "step": "第 4 关",
        "eraTag": "1991 初二下 · 时空穿梭",
        "title": "此刻与昨天：现在进行时 & 一般过去时",
        "subtitle": "表达「眼下正在做什么」与「昨天/以前发生了什么」，重温最重要的高频不规则动词过去式。",
        "memoryHook": "聊工作进展常用进行时（We are testing...），讲昨天发生的事离不开过去式（I went / saw / bought...）。把高频那十几个不规则变化顺一遍就通了。",
        "grammar": [
            {
                "title": "1. 现在进行时：be + 动词-ing（正在发生）",
                "plainRule": "表示此刻或现阶段正在进行的动作，结构永远是「am / is / are + 动词-ing」，少掉 be 动词就不成立。",
                "patterns": [
                    "What are you doing? — I am reading a book.",
                    "Look! It is raining outside.",
                ],
                "pitfall": "绝对不能直接说 “I reading a book.”，必须带上 am / is / are。",
            },
            {
                "title": "2. 一般过去时：动词变过去式，疑问否定请 did",
                "plainRule": "只要事情发生在过去（yesterday, last week, in 1990），be 动词变 was / were，实义动词变过去式：规则动词加 -ed，不规则动词单独变（go→went, see→saw, do→did, have→had）。",
                "patterns": [
                    "I was a student in 1991. / We went to the park yesterday.",
                    "否定与疑问请 did，动词同样还原：Did you see him? — I didn't see him.",
                ],
                "pitfall": "说了 “Did you went...?” 就重复变过去式了，did 后面一律接原形 go / see / have。",
            },
            {
                "title": "3. 高频不规则过去式 10 组必会",
                "plainRule": "am/is→was, are→were, do→did, have→had, go→went, come→came, see→saw, say→said, buy→bought, take→took。",
                "patterns": [
                    "go → went | see → saw | buy → bought | take → took | make → made",
                ],
                "pitfall": "read 的过去式拼写不变还是 read，但读音从 /ri:d/ 变成 /red/（和红色 red 同音）。",
            },
        ],
        "words": [
            {"word": "go", "pos": "v.", "old_meaning": "去、走（go → went → gone）", "new_meaning": "上线发布（go live）/ 继续执行（Go!）", "mnemonic": "去昨天了所以变成 went；软件上线老外最常喊 go live", "example": "I went to school by bike in 1992.", "tags": "初二复习, 不规则动词"},
            {"word": "see", "pos": "v.", "old_meaning": "看见、明白（see → saw → seen）", "new_meaning": "我明白了（I see.）/ 参见", "mnemonic": "以前是眼睛看见，聊天时说 I see 就是“懂了、明白”", "example": "Did you see the notice? Yes, I saw it yesterday.", "tags": "初二复习, 不规则动词"},
            {"word": "buy", "pos": "v.", "old_meaning": "买（buy → bought → bought）", "new_meaning": "买单 / 认可某人的观点（I buy that）", "mnemonic": "发音记忆：bought 读 /bɔːt/，记住 -ought 家族（buy→bought, think→thought）", "example": "My father bought a dictionary for me.", "tags": "初二复习, 不规则动词"},
            {"word": "take", "pos": "v.", "old_meaning": "拿走、带走（take → took → taken）", "new_meaning": "花费时间 / 截图（take a screenshot）/ 拍照", "mnemonic": "拍照叫 take a photo，截图叫 take a screenshot，都是把画面“取下来”", "example": "It took me ten minutes to walk to school.", "tags": "初二复习, 不规则动词"},
            {"word": "make", "pos": "v.", "old_meaning": "制造、做（make → made → made）", "new_meaning": "制作卡片（make a card）/ 确保（make sure）", "mnemonic": "Made in China（中国制造），每天都能看到它的过去分词", "example": "She made a cup of tea just now.", "tags": "初二复习, 高频"},
            {"word": "wait", "pos": "v./n.", "old_meaning": "等待（wait for）", "new_meaning": "系统等待超时（timeout / wait）", "mnemonic": "Please wait a moment（请稍等），wait 后面接人或物要加 for", "example": "I'm waiting for the bus at the gate.", "tags": "初二复习, 动词"},
            {"word": "run", "pos": "v./n.", "old_meaning": "跑、跑步（run → ran → run）", "new_meaning": "运行程序 / 经营（run a company）", "mnemonic": "操场上跑步和程序在容器里运行，用的都是同一个 run", "example": "The app is running smoothly now.", "tags": "初二复习, 不规则动词"},
            {"word": "send", "pos": "v.", "old_meaning": "寄出、派送（send → sent → sent）", "new_meaning": "点击发送（Send）/ 推送通知", "mnemonic": "当年寄信 send a letter，现在微信点绿色按钮就是 Send", "example": "I sent you a message two hours ago.", "tags": "初二复习, 不规则动词"},
        ],
        "sentences": [
            {"en": "Look! The students are cleaning the classroom.", "zh": "看！同学们正在打扫教室。", "note": "句首出现 Look! / Listen! 往往提示用现在进行时 are cleaning。"},
            {"en": "I was born in Fuzhou in 1977.", "zh": "我 1977 年出生在福州。", "note": "be born 表示出生，永远是过去时 was born / were born。"},
            {"en": "We took a bus to Gushan last Sunday.", "zh": "上周日我们坐公交车去了鼓山。", "note": "take 的过去式是 took；坐公交可用 take a bus 或 by bus。"},
            {"en": "Did you send the email yesterday? — Yes, I sent it at nine.", "zh": "你昨天发邮件了吗？——发了，我九点发的。", "note": "问句 Did 后面 send 用原形，答句要用过去式 sent。"},
        ],
        "quiz": [
            {"prompt": "Listen! Someone ___ an English song in the next room.", "options": ["is singing", "sings", "sang"], "answer": 0, "explain": "Listen! 提示动作正在发生，用现在进行时 is singing。"},
            {"prompt": "— Did you ___ to the bookstore yesterday? — Yes, I ___ two books.", "options": ["go / bought", "went / bought", "go / buy"], "answer": 0, "explain": "问句 Did 后用原形 go，答句是昨天发生的动作要用过去式 bought。"},
            {"prompt": "表达「我 1977 年出生在福州」，最准确的英语是：", "options": ["I was born in Fuzhou in 1977.", "I am born in Fuzhou in 1977.", "I born in Fuzhou in 1977."], "answer": 0, "explain": "出生是过去的事且必须搭配 be 动词，固定用 I was born...。"},
        ],
    },
    {
        "id": "u5",
        "step": "第 5 关",
        "eraTag": "1992 初三上 · 计划与对比",
        "title": "将来时、情态动词与比较级",
        "subtitle": "表达「打算怎么干（will / be going to）」「能不能 / 必须（can / must）」和「哪个更好更快」。",
        "memoryHook": "初三英语开始教你怎么“谈打算、比高低”。这关语法结构特别规整，掌握了就能轻松聊周末计划、提建议、做商品对比。",
        "grammar": [
            {
                "title": "1. 一般将来时：be going to vs will + 动词原形",
                "plainRule": "早就盘算好要做的计划用 be going to + 动词原形；临时决定、承诺或预测用 will + 动词原形。两个后面接的动词都是原形！",
                "patterns": [
                    "I am going to review ten words tonight.",
                    "Don't worry, I will help you tomorrow.",
                ],
                "pitfall": "will 没人称变化，无论 I / he / they 后面都用 will，且 will not 缩写为 won't。",
            },
            {
                "title": "2. 情态动词 3 剑客（can / may / must）",
                "plainRule": "can（会、能够，过去式 could）、may（可以、也许）、must（必须）。情态动词是“VIP”，不随人称加 s，后面动词必须用原形；否定直接加 not。",
                "patterns": [
                    "Can you swim? / You mustn't park here.（禁止）",
                    "Must I finish it today? — No, you needn't.（不必，不用 mustn't）",
                ],
                "pitfall": "May I...?（我可以吗）否定回答礼貌起见用 No, you can't / please don't，较少直接用 mustn't。",
            },
            {
                "title": "3. 形容词比较级与最高级（-er / -est 与 more / most）",
                "plainRule": "短词直接在词尾加 -er（更……）和 -est（最……）；长词（多音节）在前面加 more / most；常见不规则：good→better→best，bad→worse→worst，many/much→more→most。",
                "patterns": [
                    "Today is warmer than yesterday. / This is the fastest train.",
                    "This book is more interesting than that one.",
                ],
                "pitfall": "最高级前面通常带 the（the best），比较级标志词后面常带 than（比……）。",
            },
        ],
        "words": [
            {"word": "can", "pos": "modal v./n.", "old_meaning": "能、会；金属罐头", "new_meaning": "权限允许 / 易拉罐", "mnemonic": "作动词是「能够」，作名词还是「罐头 / 易拉罐」", "example": "Can you hear me clearly? Yes, I can.", "tags": "初三复习, 情态动词"},
            {"word": "must", "pos": "modal v.", "old_meaning": "必须、一定", "new_meaning": "必填项（must-have / must）", "mnemonic": "软件提示 Must not be empty 就是「不能为空（必填）」", "example": "We must check the data before leaving.", "tags": "初三复习, 情态动词"},
            {"word": "plan", "pos": "n./v.", "old_meaning": "计划、打算", "new_meaning": "套餐档位（Free Plan）/ 方案", "mnemonic": "云平台说的 Free Plan / Pro Plan，就是「免费方案 / 专业套餐」", "example": "What is your plan for the weekend?", "tags": "初三复习, 常用"},
            {"word": "fast", "pos": "adj./adv.", "old_meaning": "快的、迅速地", "new_meaning": "快速模式（fast → faster → fastest）", "mnemonic": "fast 的副词也是 fast，不用加 ly，没有 fastly 这个词！", "example": "The new site loads much faster than before.", "tags": "初三复习, 形容词"},
            {"word": "good", "pos": "adj.", "old_meaning": "好的（better 更好 / best 最好）", "new_meaning": "按钮「记住了（Good）」", "mnemonic": "复习微卡片点 Good，就是「掌握得很好」", "example": "Practice makes it better and better.", "tags": "初三复习, 形容词"},
            {"word": "easy", "pos": "adj.", "old_meaning": "容易的、轻松的（easier / easiest）", "new_meaning": "易上手（easy to use）", "mnemonic": "辅音+y 结尾，变比较级要改 y 为 i 加 er → easier", "example": "This method is much easier to remember.", "tags": "初三复习, 形容词"},
            {"word": "try", "pos": "v./n.", "old_meaning": "尝试、努力", "new_meaning": "试用版（Try now）/ 重试（retry）", "mnemonic": "re-（再）+ try（试）= retry 重试", "example": "Let's try another way to solve this.", "tags": "初三复习, 动词"},
            {"word": "keep", "pos": "v.", "old_meaning": "保持、保存（keep → kept → kept）", "new_meaning": "保留本地文件 / 保持连接（keep alive）", "mnemonic": "Keep going（坚持住）！保持就是不断积累", "example": "Please keep calm and keep learning every day.", "tags": "初三复习, 动词"},
        ],
        "sentences": [
            {"en": "I'm going to visit my old classmates next week.", "zh": "我打算下周去拜访老同学。", "note": "已规划好的将来动作，用 be going to。"},
            {"en": "Can you help me check this sentence? — Sure, I will.", "zh": "你能帮我检查一下这句话吗？——当然，我来帮。", "note": "can 和 will 后面接的动词一律是原形。"},
            {"en": "An e-dictionary is faster and lighter than a paper book.", "zh": "电子词典比纸质书更快也更轻便。", "note": "faster and lighter 是比较级并列，搭配 than。"},
            {"en": "This is the best way to review old words.", "zh": "这是复习旧单词最好的方法。", "note": "good → better → best，最高级前加 the。"},
        ],
        "quiz": [
            {"prompt": "— Must I hand in the homework today? — No, you ___.", "options": ["needn't", "mustn't", "can't"], "answer": 0, "explain": "Must 开头提问，否定回答表示“不必”要用 No, you needn't / don't have to（mustn't 意思是严禁）。"},
            {"prompt": "This tool makes learning much ___ than before.", "options": ["easier", "easy", "more easy"], "answer": 0, "explain": "than 前用比较级，easy 改 y 为 i 加 er 变成 easier。"},
            {"prompt": "Look at those dark clouds. It ___ rain soon.", "options": ["is going to", "will be", "goes to"], "answer": 0, "explain": "根据眼下已有迹象（乌云密布）推断即将发生，常用 be going to + 原形。"},
        ],
    },
    {
        "id": "u6",
        "step": "第 6 关",
        "eraTag": "初三进阶 → 今日数字生活",
        "title": "现在完成时 & 课本旧词的新面孔",
        "subtitle": "搞懂「以前做了且现在还有用」的现在完成时，并把当年初中课本词瞬间连上今日电脑/手机/AI 词义！",
        "memoryHook": "当年中学背过 save（救人）、window（窗户）、cloud（云朵）、mouse（老鼠）、branch（树枝）、address（住址），其实今日天天见到的电脑与互联网词义全是从它们长出来的！",
        "grammar": [
            {
                "title": "1. 现在完成时：have / has + 过去分词",
                "plainRule": "表达「过去发生但影响延续到现在，或从过去一直持续到现在」的动作，结构是 have / has + 动词过去分词（done）。常搭配 already（已经）、yet（还没）、for + 时间段、since + 起始时间点。",
                "patterns": [
                    "I have learned 500 words already. / Have you finished yet?",
                    "She has lived in Fuzhou since 1977 / for thirty years.",
                ],
                "pitfall": "区分 have been to（去过某地，人已回）与 have gone to（去了某地，还在路上或没回）。",
            },
            {
                "title": "2. There be 句型（某地有某物）",
                "plainRule": "表示「某处存在某人某物」用 There is / There are，不和 have 混用！遵循就近原则：靠近 there be 的第一个名词是单数就用 is，复数就用 are。",
                "patterns": [
                    "There is a pen and two books on the desk.",
                    "There are many useful examples in this app.",
                ],
                "pitfall": "切忌中文式英语 “There have two books”，表示「某处有」只能用 There is / There are。",
            },
            {
                "title": "3. 「旧词新意」认知桥接法",
                "plainRule": "老外发明计算机和互联网时，没有全造生僻词，而是直接把初中课本里最常见的具体名词/动词搬到屏幕里用！抓住画面联想，一个词顶十个。",
                "patterns": [
                    "save（救下来不丢）→ 保存文件 | window（看外面的窗）→ 程序窗口",
                    "branch（大树分杈）→ 代码分支 | address（信封住址）→ 网址 / IP 地址",
                ],
                "pitfall": "看到熟悉的简单词翻译不通时，千万别死背新词典，先想它原始画面里“核心动作或形状”是什么。",
            },
        ],
        "words": [
            {"word": "save", "pos": "v.", "old_meaning": "挽救、救命；省钱", "new_meaning": "保存文件 / 点「保存」（Save）", "mnemonic": "把辛苦写好的一页纸从“断电消失”的险境里“救”到硬盘里", "example": "Remember to save your changes before closing.", "tags": "初三衔接, 旧词新意"},
            {"word": "window", "pos": "n.", "old_meaning": "窗户（教室玻璃窗）", "new_meaning": "电脑窗口 / Windows 操作系统", "mnemonic": "教室窗户让你透过墙看到外面的世界，电脑窗口让你看清一个个程序", "example": "Open a new browser window to preview the site.", "tags": "初三衔接, 旧词新意"},
            {"word": "cloud", "pos": "n.", "old_meaning": "天上的云朵", "new_meaning": "云端服务器 / 云计算（Cloud）", "mnemonic": "数据不存本机抽屉里，而是像云一样飘在远程机房上，随时随地能取用", "example": "We have saved our cards in the cloud.", "tags": "初三衔接, 旧词新意"},
            {"word": "mouse", "pos": "n.", "old_meaning": "小老鼠（复数 mice）", "new_meaning": "鼠标（长尾巴 + 圆滚滚）", "mnemonic": "早期鼠标圆身拖长线，实在太像一只小老鼠", "example": "Click the button with your mouse.", "tags": "初三衔接, 旧词新意"},
            {"word": "branch", "pos": "n./v.", "old_meaning": "树枝、树杈；银行分行", "new_meaning": "代码分支（Git branch main）", "mnemonic": "从主干分出一根小树枝试错改代码，互不影响主干", "example": "Deploy the project from the main branch.", "tags": "初三衔接, 旧词新意"},
            {"word": "address", "pos": "n./v.", "old_meaning": "通信地址、门牌号", "new_meaning": "网址（URL）/ 邮箱地址 / 处理解决", "mnemonic": "以前写信填福州门牌号，现在上网填网址和邮箱地址", "example": "Type the web address in your browser.", "tags": "初三衔接, 旧词新意"},
            {"word": "file", "pos": "n./v.", "old_meaning": "文件袋、档案夹", "new_meaning": "电脑文件 / 归档（file）", "mnemonic": "以前办公室铁皮柜里的牛皮纸文件袋，搬进电脑里就成了 File", "example": "Export the backup file to your computer.", "tags": "初三衔接, 旧词新意"},
            {"word": "key", "pos": "n./adj.", "old_meaning": "钥匙", "new_meaning": "键盘按键 / 密钥（API Key）/ 关键的", "mnemonic": "拿钥匙才能开自家大门；拿 API Key 这把“数字钥匙”才能连云平台", "example": "Keep your API key safe and never share it.", "tags": "初三衔接, 旧词新意"},
            {"word": "port", "pos": "n.", "old_meaning": "海港、港口（比如马尾港）", "new_meaning": "电脑接口 / 网络端口（Port 3000）", "mnemonic": "船靠岸进出货物的“港口”，变成服务器收发数据的“窗口号”", "example": "The server listens on port 3000.", "tags": "初三衔接, 旧词新意"},
            {"word": "bug", "pos": "n.", "old_meaning": "小虫子、臭虫", "new_meaning": "程序漏洞 / 小故障", "mnemonic": "当年真有飞蛾钻进早期计算机继电器导致死机，从此故障就叫抓虫子 (debug)", "example": "We found and fixed a small bug yesterday.", "tags": "初三衔接, 旧词新意"},
        ],
        "sentences": [
            {"en": "Have you backed up your cards yet? — Yes, I have just saved the file.", "zh": "你备份卡片了吗？——备份了，我刚保存好文件。", "note": "yet 常用于完成时疑问/否定句末，just 表示刚刚完成。"},
            {"en": "There is a useful search bar and twenty dictionaries on this page.", "zh": "这个页面上有一个好用的搜索栏和二十部词典。", "note": "There be 就近原则：紧挨着的 a search bar 是单数，所以用 There is。"},
            {"en": "I haven't touched English for years, so I want to start from the basics.", "zh": "我好几年没碰英语了，所以想从基础重新捡起。", "note": "for years（好几年）是时间段，配合现在完成时 haven't touched。"},
            {"en": "Click Save to store your changes in the cloud.", "zh": "点击保存，把你的修改存到云端。", "note": "一句里面包含 save、store、cloud 三个“初中旧词新用”。"},
        ],
        "quiz": [
            {"prompt": "There ___ a book and two pens on the teacher's desk.", "options": ["is", "are", "have"], "answer": 0, "explain": "There be 遵循就近原则，靠近它的 a book 是单数，所以用 is，且不能用 have。"},
            {"prompt": "I have lived in Fuzhou ___ nearly thirty years.", "options": ["for", "since", "in"], "answer": 0, "explain": "nearly thirty years 是时间段（多久），搭配 for；若是 1996（时间点）则用 since。"},
            {"prompt": "电脑屏幕上点击「Save」时，最贴近它初中本义（救人/保住）的联想是：", "options": ["把辛苦写好的内容从丢失险境中抢救并保存下来", "彻底删除不要的数据", "把网页放大"], "answer": 0, "explain": "save 本义就是救下、留下不失去，所以保存文件和救命是同一个核心画面。"},
        ],
    },
]

WORD_TO_UNIT_MAP: dict[str, dict[str, str]] = {}
for _unit in UNITS:
    for _w in _unit["words"]:
        _key = _w["word"].strip().lower()
        if _key not in WORD_TO_UNIT_MAP:
            WORD_TO_UNIT_MAP[_key] = {
                "unitId": _unit["id"],
                "step": _unit["step"],
                "unitTitle": _unit["title"],
                "old_meaning": _w["old_meaning"],
                "new_meaning": _w["new_meaning"],
                "mnemonic": _w["mnemonic"],
                "example": _w["example"],
                "tags": _w["tags"],
            }


def get_curriculum_payload() -> dict[str, Any]:
    total_words = sum(len(u["words"]) for u in UNITS)
    total_quiz = sum(len(u["quiz"]) for u in UNITS)
    return {
        "eraTitle": "1990 福州初中英语时光机 · 零门槛重温导航",
        "eraDesc": "致 1977 年出生、在榕城校园读过初中的你：从 26 个字母、This is a pen 到常用时态，再把老课本词汇一键桥接到今天的日常与数码生活。",
        "unitCount": len(UNITS),
        "totalWords": total_words,
        "totalQuiz": total_quiz,
        "units": UNITS,
    }


def lookup_junior_hint(word: str) -> dict[str, str] | None:
    clean = word.strip().lower()
    return WORD_TO_UNIT_MAP.get(clean)
