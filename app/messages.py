"""Everything the agent says, in English and Hindi. Fixed text, so it never promises something wrong."""

EN = {
    "menu": "Hello {name}, this is the repair service about your {appliance} visit, {slot}. "
            "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
    "wrong_key": "Sorry, that is not one of the choices.",
    "confirmed": "Thank you, I need a few details for the technician.",
    "cancelled": "Your visit is cancelled. There is no fee. Thank you for telling us.",
    "reschedule": "Sure, let us find a new time. I need a few details first.",
    "ask_problem": "What is the problem with your {appliance}?",
    "ask_landmark": "Which landmark is near your home?",
    "ask_slot": "Which time suits you tomorrow? These are open: {slots}.",
    "slot_full": "Sorry, {full} is already full. These are open: {slots}. Which one suits you?",
    "offer_slot": "Is {slot} tomorrow fine for you?",
    "not_home": "No problem, we will not come at that time. Would another time tomorrow suit you? Open: {slots}.",
    "answer": "{answer}",
    "dont_know": "I do not have that answer. I have passed your question to our team, and they will contact you.",
    "human_will_call": "Thank you. A team member will contact you to settle this.",
    "urgent": "Please stop using the appliance. If it is safe, switch it off at the main switch and stay away from it. "
              "I am passing this to our team as urgent.",
    "stop_calling": "Understood. We will not call you again. Sorry for the trouble.",
    "done": "Your visit is set for tomorrow, {slot}. Thank you.",
}

HI = {
    "menu": "नमस्ते {name}, यह रिपेयर सर्विस से आपकी {appliance} विज़िट ({slot}) के बारे में कॉल है। "
            "कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।",
    "wrong_key": "माफ़ कीजिए, यह विकल्प सही नहीं है।",
    "confirmed": "धन्यवाद, टेक्नीशियन के लिए कुछ जानकारी चाहिए।",
    "cancelled": "आपकी विज़िट रद्द कर दी गई है। कोई शुल्क नहीं है। बताने के लिए धन्यवाद।",
    "reschedule": "ठीक है, नया समय तय करते हैं। पहले कुछ जानकारी चाहिए।",
    "ask_problem": "आपकी {appliance} में क्या समस्या है?",
    "ask_landmark": "आपके घर के पास कौन सी जानी-पहचानी जगह है?",
    "ask_slot": "कल कौन सा समय ठीक रहेगा? ये समय खाली हैं: {slots}।",
    "slot_full": "माफ़ कीजिए, {full} का समय भर चुका है। ये समय खाली हैं: {slots}। कौन सा ठीक रहेगा?",
    "offer_slot": "क्या कल {slot} का समय ठीक है?",
    "not_home": "कोई बात नहीं, हम उस समय नहीं आएँगे। क्या कल कोई और समय ठीक रहेगा? खाली समय: {slots}।",
    "answer": "{answer}",
    "dont_know": "मेरे पास इसका जवाब नहीं है। मैंने आपका सवाल हमारी टीम को भेज दिया है, वे आपसे संपर्क करेंगे।",
    "human_will_call": "धन्यवाद। हमारी टीम का सदस्य आपसे संपर्क करेगा।",
    "urgent": "कृपया उपकरण का इस्तेमाल बंद करें। अगर सुरक्षित हो तो मेन स्विच बंद करें और उससे दूर रहें। "
              "मैं यह बात तुरंत हमारी टीम को भेज रहा हूँ।",
    "stop_calling": "ठीक है। हम आपको दोबारा कॉल नहीं करेंगे। असुविधा के लिए क्षमा करें।",
    "done": "आपकी विज़िट कल {slot} के लिए तय है। धन्यवाद।",
}


def say_in(language: str, key: str, **values) -> str:
    return (HI if language == "hi" else EN)[key].format(**values)
