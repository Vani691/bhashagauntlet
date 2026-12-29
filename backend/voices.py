"""Curated languages, official tags, Pro-compatible voices, and stress-test presets."""

from __future__ import annotations

LANGUAGES = [
    {"code": "hi-IN", "short": "HI", "label": "Hindi", "native": "हिन्दी"},
    {"code": "en-IN", "short": "EN", "label": "English (India)", "native": "English"},
    {"code": "bn-IN", "short": "BN", "label": "Bengali", "native": "বাংলা"},
    {"code": "ta-IN", "short": "TA", "label": "Tamil", "native": "தமிழ்"},
    {"code": "te-IN", "short": "TE", "label": "Telugu", "native": "తెలుగు"},
    {"code": "gu-IN", "short": "GU", "label": "Gujarati", "native": "ગુજરાતી"},
    {"code": "kn-IN", "short": "KN", "label": "Kannada", "native": "ಕನ್ನಡ"},
    {"code": "ml-IN", "short": "ML", "label": "Malayalam", "native": "മലയാളം"},
    {"code": "mr-IN", "short": "MR", "label": "Marathi", "native": "मराठी"},
    {"code": "pa-IN", "short": "PA", "label": "Punjabi", "native": "ਪੰਜਾਬੀ"},
    {"code": "od-IN", "short": "OD", "label": "Odia", "native": "ଓଡ଼ିଆ"},
]

EMOTION_TAGS = [
    {"tag": "<happy>", "close": "</happy>", "desc": "Joy, good news", "reliability": "high"},
    {"tag": "<sad>", "close": "</sad>", "desc": "Grief, a goodbye", "reliability": "medium"},
    {"tag": "<angry>", "close": "</angry>", "desc": "Anger, confrontation", "reliability": "high"},
    {"tag": "<fear>", "close": "</fear>", "desc": "Panic, suspense", "reliability": "medium"},
    {"tag": "<confused>", "close": "</confused>", "desc": "Doubt, puzzlement", "reliability": "medium"},
    {"tag": "<lust>", "close": "</lust>", "desc": "Romance between adults", "reliability": "low"},
    {"tag": "<whisper>", "close": "</whisper>", "desc": "Secrets, night scenes (can fade)", "reliability": "medium"},
    {"tag": "<shout>", "close": "</shout>", "desc": "Warnings, calling out", "reliability": "high"},
]

SOUND_TAGS = [
    {"tag": "[LAUGH]", "desc": "Amusement, relief", "reliability": "medium"},
    {"tag": "[CRY]", "desc": "Grief, overwhelmed", "reliability": "low"},
    {"tag": "[SIGH]", "desc": "Tiredness, giving in", "reliability": "medium"},
    {"tag": "[COUGH]", "desc": "Illness, awkward pause", "reliability": "low"},
]

VALID_EMOTIONS = {t["tag"].strip("<>") for t in EMOTION_TAGS}
VALID_SOUNDS = {t["tag"].strip("[]") for t in SOUND_TAGS}

# Pro-compatible voices grouped by use case (excludes the 39 Dec-2026 Flash-only voices).
VOICE_GROUPS = [
    {
        "group": "Friendly Companion",
        "voices": [
            {"id": "aparna_en_companion", "label": "Aparna (EN Companion)"},
            {"id": "roopa_hi_companion", "label": "Roopa (HI Companion)"},
            {"id": "suman_hi_companion", "label": "Suman (HI Companion)"},
            {"id": "shalini_hi_companion", "label": "Shalini (HI Companion)"},
            {"id": "shubh_enhi_companion", "label": "Shubh (EN-HI Companion)"},
            {"id": "simran_en_therapist", "label": "Simran (EN Warm)"},
        ],
    },
    {
        "group": "Soft & Whisper-Friendly",
        "voices": [
            {"id": "simran_hi_latenight", "label": "Simran (HI Late Night)"},
            {"id": "ratan_hi_latenight_warm", "label": "Ratan (HI Late Night Warm)"},
            {"id": "chandrika_en_stories", "label": "Chandrika (EN Stories)"},
            {"id": "ratan_hi_latenight", "label": "Ratan (HI Late Night)"},
            {"id": "roopa_hi_narration", "label": "Roopa (HI Narration)"},
            {"id": "sanchita_enhi_companion", "label": "Sanchita (EN-HI Companion)"},
            {"id": "neha_en_latenight", "label": "Neha (EN Late Night)"},
        ],
    },
    {
        "group": "Horror & Suspense",
        "voices": [
            {"id": "mukul_hi_suspense", "label": "Mukul (HI Suspense)"},
            {"id": "rustom_en_suspense", "label": "Rustom (EN Suspense)"},
            {"id": "aravind_ta_suspense", "label": "Aravind (TA Suspense)"},
            {"id": "varun_en_suspense", "label": "Varun (EN Suspense)"},
            {"id": "bimal_bn_suspense", "label": "Bimal (BN Suspense)"},
            {"id": "shubh_hi_stories_mixed", "label": "Shubh (HI Stories Mixed)"},
        ],
    },
    {
        "group": "Romantic Story",
        "voices": [
            {"id": "sanchita_hi_romantic", "label": "Sanchita (HI Romantic)"},
            {"id": "ishita_enhi_companion", "label": "Ishita (EN-HI Companion)"},
        ],
    },
    {
        "group": "Kids & Cartoons",
        "voices": [
            {"id": "chhavi_hi_kids", "label": "Chhavi (HI Kids)"},
            {"id": "kunal_hi_kids", "label": "Kunal (HI Kids)"},
            {"id": "ashok_hi_character", "label": "Ashok (HI Character)"},
            {"id": "ritu_hi_kids", "label": "Ritu (HI Kids)"},
            {"id": "advait_hi_character", "label": "Advait (HI Character)"},
            {"id": "nupur_en_kids", "label": "Nupur (EN Kids)"},
        ],
    },
    {
        "group": "Ads, Reels & Social",
        "voices": [
            {"id": "ishita_hi_ads_informal", "label": "Ishita (HI Ads Informal)"},
            {"id": "shubh_hi_ads", "label": "Shubh (HI Ads)"},
            {"id": "sunny_hi_ads", "label": "Sunny (HI Ads)"},
            {"id": "varun_en_ads", "label": "Varun (EN Ads)"},
            {"id": "rehan_hi_social", "label": "Rehan (HI Social)"},
            {"id": "ritu_hi_social_lively", "label": "Ritu (HI Social Lively)"},
            {"id": "ojas_en_social", "label": "Ojas (EN Social)"},
        ],
    },
    {
        "group": "Regional Narration",
        "voices": [
            {"id": "mrunal_mr_narration", "label": "Mrunal (MR Narration)"},
            {"id": "mukul_mr_stories", "label": "Mukul (MR Stories)"},
            {"id": "gokul_ta_narration", "label": "Gokul (TA Narration)"},
            {"id": "kavitha_te_narration", "label": "Kavitha (TE Narration)"},
            {"id": "tarun_te_narration", "label": "Tarun (TE Narration)"},
            {"id": "suchitra_kn_narration", "label": "Suchitra (KN Narration)"},
            {"id": "harpreet_pa_narration", "label": "Harpreet (PA Narration)"},
        ],
    },
    {
        "group": "Podcast & Documentary",
        "voices": [
            {"id": "ritu_hi_conversation", "label": "Ritu (HI Conversation)"},
            {"id": "dev_en_conversational", "label": "Dev (EN Conversational)"},
            {"id": "anand_hi_documentary", "label": "Anand (HI Documentary)"},
            {"id": "girish_en_documentary", "label": "Girish (EN Documentary)"},
            {"id": "shubh_en_narration", "label": "Shubh (EN Narration)"},
            {"id": "ratan_hi_sports", "label": "Ratan (HI Sports)"},
        ],
    },
]

STRESS_PRESETS = [
    {
        "id": "happy_laugh",
        "title": "Joy + Laugh",
        "category": "Baseline",
        "language_code": "en-IN",
        "speaker": "aparna_en_companion",
        "text": "<happy>You actually came back! [LAUGH] Wait, I knew you would make it before midnight.",
        "goal": "High-reliability sanity check for <happy> and [LAUGH].",
    },
    {
        "id": "whisper_fade",
        "title": "Whisper Fade",
        "category": "Edge Case",
        "language_code": "en-IN",
        "speaker": "neha_en_latenight",
        "text": "<whisper>Don't turn around right now. Keep walking past the gate like nothing happened. I think someone followed us all the way from the station, and they are standing right behind that yellow car.",
        "goal": "Checks whether <whisper> fades across multiple sentences in one call.",
    },
    {
        "id": "horror_switch",
        "title": "Fear -> Happy",
        "category": "Emotion Switch",
        "language_code": "en-IN",
        "speaker": "rustom_en_suspense",
        "text": "<fear>Who's there? The door... it's open. I swear I locked it! <happy>Oh, it's just you! [LAUGH]</happy> Seriously, come in before I faint.",
        "goal": "Tests rapid mid-script emotion switching and closing tag </happy>.",
    },
    {
        "id": "native_script",
        "title": "Native Script",
        "category": "Code-Mix",
        "language_code": "en-IN",
        "speaker": "shubh_enhi_companion",
        "text": "<happy>Good news! Your ticket to वाराणसी on 3 November is confirmed. [SIGH] Finally, a real break!",
        "goal": "Verifies pronunciation of native script city names and spelled dates.",
    },
    {
        "id": "hindi_hinglish",
        "title": "Hindi Expressive",
        "category": "Multilingual",
        "language_code": "hi-IN",
        "speaker": "mukul_hi_suspense",
        "text": "<fear>रुको... दरवाज़े के पीछे कोई है! <whisper>आवाज़ मत करना, लाइट बंद कर दो।</whisper>",
        "goal": "Tests Hindi native script + <fear> to <whisper> transition.",
    },
    {
        "id": "hard_tags",
        "title": "Cry & Cough",
        "category": "Hard Tags",
        "language_code": "hi-IN",
        "speaker": "roopa_hi_companion",
        "text": "<sad>मुझे लगा था हम फिर मिलेंगे... [SIGH] पर अब बहुत देर हो चुकी है। [CRY] अपना ख्याल रखना।",
        "goal": "Stress-tests harder sound tags ([CRY] / [SIGH]) — try 2-3 takes!",
    },
    {
        "id": "marathi_warm",
        "title": "Marathi Story",
        "category": "Multilingual",
        "language_code": "mr-IN",
        "speaker": "mrunal_mr_narration",
        "text": "<happy>अरे वा! तू आलास! [LAUGH] चल, गरम चहा पिऊया आणि जुन्या गोष्टी आठवूया.",
        "goal": "Checks Marathi expressive prosody and natural laugh timing.",
    },
    {
        "id": "tamil_suspense",
        "title": "Tamil Suspense",
        "category": "Multilingual",
        "language_code": "ta-IN",
        "speaker": "aravind_ta_suspense",
        "text": "<fear>யாரு அங்கே? <whisper>சத்தம் போடாதே... வெளியே யாரோ இருக்காங்க!</whisper>",
        "goal": "Checks Tamil emotion switch with English tags.",
    },
    {
        "id": "shout_warning",
        "title": "Shout Warning",
        "category": "High Energy",
        "language_code": "en-IN",
        "speaker": "ashwin_en_sports_energetic",
        "text": "<shout>Stop! Look out behind you! That auto is coming way too fast!</shout> <confused>Whoa... are you okay?",
        "goal": "Tests peak intensity <shout> dropping into <confused>.",
    },
    {
        "id": "telugu_joy",
        "title": "Telugu Good News",
        "category": "Multilingual",
        "language_code": "te-IN",
        "speaker": "kavitha_te_narration",
        "text": "<happy>అద్భుతం! మనకు ఆ ప్రాజెక్ట్ దక్కింది! [LAUGH] ఇప్పుడే అందరికీ చెప్తాను.",
        "goal": "Checks Telugu script + <happy> + [LAUGH].",
    },
]
