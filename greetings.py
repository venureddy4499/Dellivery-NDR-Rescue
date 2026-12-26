"""The greeting only needs the failure reason and language, never a name or phone."""

LANGUAGES = ("en", "hi", "hinglish", "ta")
OPENINGS = {
    "CUSTOMER_NOT_REACHABLE": (
        "We couldn't reach you for delivery. Which day and time slot work for you?",
        "डिलीवरी के समय आपसे संपर्क नहीं हो पाया। किस दिन और किस समय आएँ?",
        "Delivery ke time aapse baat nahi ho paayi. Kis din aur kis time aayein?",
        "டெலிவரியின்போது உங்களைத் தொடர்புகொள்ள முடியவில்லை. எந்த நாளில், எந்த நேரத்தில் வரலாம்?",
    ),
    "ADDRESS_ISSUE": (
        "We couldn't find your address. Please share your house number, street, nearby landmark and six-digit PIN code.",
        "हमें आपका पता नहीं मिला। कृपया मकान नंबर, गली, पास की कोई पहचान और छह अंकों का पिन कोड भेजें।",
        "Address nahi mila. House number, street, paas ka landmark aur 6-digit PIN code bhej dijiye.",
        "முகவரியைக் கண்டுபிடிக்க முடியவில்லை. வீட்டு எண், தெரு, அருகிலுள்ள அடையாளம் மற்றும் ஆறு இலக்க அஞ்சல் குறியீட்டை அனுப்புங்கள்.",
    ),
    "FUTURE_DELIVERY_REQUESTED": (
        "You asked for delivery later. Which day works best, and would you like morning, afternoon or evening?",
        "आपने बाद में डिलीवरी के लिए कहा था। किस दिन आएँ और किस समय, सुबह, दोपहर या शाम?",
        "Aapne delivery baad mein maangi thi. Kaun sa din aur slot theek hai, subah, dopahar ya shaam?",
        "பிறகு டெலிவரி செய்யச் சொன்னீர்கள். எந்த நாளில் வரலாம்? காலை, மதியம் அல்லது மாலை?",
    ),
    "CUSTOMER_REFUSED": (
        "The courier marked this order as refused. Do you still want it, or should we return it?",
        "कूरियर ने दर्ज किया है कि आपने ऑर्डर लेने से मना किया। क्या आप इसे लेना चाहते हैं या वापस भेज दें?",
        "Courier ne order refused mark kiya hai. Aapko order chahiye ya wapas bhej dein?",
        "ஆர்டரை ஏற்க மறுத்ததாகப் பதிவாகியுள்ளது. உங்களுக்கு இன்னும் வேண்டுமா அல்லது திருப்பி அனுப்பவா?",
    ),
    "COD_NOT_READY": (
        "Cash wasn't ready at delivery. Would you prefer an online payment link or another delivery time?",
        "डिलीवरी के समय नकद उपलब्ध नहीं था। ऑनलाइन भुगतान का लिंक चाहिए या किसी और समय आएँ?",
        "Delivery ke time cash ready nahi tha. Online payment link chahiye ya doosre time aayein?",
        "டெலிவரி நேரத்தில் பணம் தயாராக இல்லை. ஆன்லைனில் செலுத்த இணைப்பு வேண்டுமா அல்லது வேறு நேரத்தில் வரலாமா?",
    ),
}


def greeting(reason, language):
    phrases = OPENINGS.get(reason)
    if not phrases:
        return "We couldn't complete your delivery. How can we help?"
    if language not in LANGUAGES:
        return phrases[0] + " You can reply in English, हिन्दी, Hinglish or தமிழ்."
    return phrases[LANGUAGES.index(language)]
