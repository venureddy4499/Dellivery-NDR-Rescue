from greetings import LANGUAGES

# Each row follows the same order as greeting() in lesson 1.
WORDS = {
    'ask': ('Which day and slot? Choose morning, afternoon or evening.', 'किस दिन और किस समय आएँ? सुबह, दोपहर या शाम?', 'Kaun sa din aur slot? Subah, dopahar ya shaam?', 'எந்த நாள், எந்த நேரம்? காலை, மதியம் அல்லது மாலை?'),
    'dates': ('Please choose an available date and slot', 'इनमें से दिन और समय चुनें', 'Inmein se date aur time chuniye', 'கிடைக்கும் தேதி மற்றும் நேரத்தைத் தேர்ந்தெடுக்கவும்'),
    'morning': ('morning','सुबह','subah','காலை'),
    'afternoon': ('afternoon','दोपहर','dopahar','மதியம்'),
    'evening': ('evening','शाम','shaam','மாலை'),
    'confirm': ('Please confirm with Yes or No.', 'कृपया हाँ या नहीं कहें।', 'Haan ya nahi se confirm karein.', 'ஆம் அல்லது இல்லை என்று உறுதி செய்யவும்.'),
    'reattempt': ('Deliver again', 'फिर से डिलीवरी', 'Phir se delivery', 'மீண்டும் டெலிவரி'),
    'address': ('Update delivery address', 'डिलीवरी का पता बदलें', 'Address update karein', 'முகவரியை மாற்றவும்'),
    'payment-mode': ('Switch to prepaid and request a payment link', 'ऑनलाइन भुगतान के लिए लिंक मँगाएँ', 'Prepaid karke payment link mangayein', 'ஆன்லைனில் செலுத்த இணைப்பு கோரவும்'),
    'rto': ('Return the order to the sender', 'ऑर्डर वापस भेजें', 'Order wapas bhejein', 'ஆர்டரைத் திருப்பி அனுப்பவும்'),
    'done': ('Confirmed', 'पुष्टि हो गई', 'Confirm ho gaya', 'உறுதி செய்யப்பட்டது'),
    'demo': ('Practice only. No real change.', 'यह सिर्फ़ अभ्यास है।', 'Sirf practice hai.', 'இது பயிற்சி மட்டுமே.'),
    'pin': ('Please send a valid, serviceable six-digit PIN code.', 'कृपया सेवा क्षेत्र का सही छह अंकों का पिन कोड भेजें।', 'Service area ka valid 6-digit PIN bhejiye.', 'சேவை உள்ள சரியான ஆறு இலக்க அஞ்சல் குறியீட்டை அனுப்பவும்.'),
    'details': ('Please include the house number, street and a nearby landmark.', 'मकान नंबर, गली और पास की पहचान भेजें।', 'House number, street aur landmark bhejiye.', 'வீட்டு எண், தெரு, அருகிலுள்ள அடையாளம் அனுப்பவும்.'),
    'close': ('Sorry for the trouble. I’ll close this chat now.', 'असुविधा के लिए खेद है। अब यह बातचीत बंद कर रहा हूँ।', 'Takleef ke liye sorry. Chat yahin band karte hain.', 'சிரமத்திற்கு மன்னிக்கவும். உரையாடலை முடிக்கிறேன்.'),
    'safe': ('I cannot promise a refund, discount or free delivery. I can help with your delivery.', 'मैं रिफंड, छूट या मुफ़्त डिलीवरी का वादा नहीं कर सकता। डिलीवरी में मदद कर सकता हूँ।', 'Refund, discount ya free delivery ka promise nahi kar sakte. Delivery mein help kar sakte hain.', 'பணம் திரும்புதல், தள்ளுபடி அல்லது இலவச டெலிவரிக்கு உறுதி தர முடியாது. டெலிவரிக்கு உதவ முடியும்.'),
    'help': ('I can help with delivery time, address, online payment or a return.', 'मैं समय, पता, ऑनलाइन भुगतान या वापसी में मदद कर सकता हूँ।', 'Delivery time, address, online payment ya return mein help kar sakte hain.', 'நேரம், முகவரி, ஆன்லைன் பணம் அல்லது திருப்பி அனுப்ப உதவ முடியும்.'),
    'human': ('I’ve sent this to our support team.', 'हमारी टीम को बता दिया है।', 'Support team ko bata diya hai.', 'உதவிக் குழுவிற்கு அனுப்பிவிட்டேன்.'),
    'reminder': ('Do you still need help with this delivery?', 'क्या आपको अभी भी डिलीवरी में मदद चाहिए?', 'Delivery mein abhi bhi help chahiye?', 'டெலிவரிக்கு இன்னும் உதவி வேண்டுமா?'),
    'wait': ('I could not verify the change yet. Our team will check.', 'अभी बदलाव की पुष्टि नहीं हुई। टीम जाँच करेगी।', 'Abhi change confirm nahi hua. Team check karegi.', 'மாற்றத்தை உறுதிப்படுத்த முடியவில்லை. எங்கள் குழு சரிபார்க்கும்.'),
}
def say(c, key):
    return WORDS[key][LANGUAGES.index(c['lang'])]
