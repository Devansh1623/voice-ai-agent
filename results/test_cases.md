# Test case results

Made by `python cases.py`. Each case starts from fresh mock data.

| Case | Customer behaviour | Decision | Sent to human | Result |
|---|---|---|---|---|
| 1 | Presses 7, twice | `hold_slot_for_human`: Wrong key 2 times, so we do not know what the customer wants | Yes | Pass |
| 2 | Does not answer, two calls | `hold_slot_for_human`: No answer after 2 calls, so the visit is not confirmed | Yes | Pass |
| 3 | Presses 1, then says "Actually, I will not be home" | `free_slot_and_agree_new_date`: Customer will not be home and gave no new time | Yes | Pass |
| 4 | Says "Come sometime after lunch, maybe" and stays unsure | `hold_slot_for_human`: The customer's preferred time is still unclear | Yes | Pass |
| 4b | Same vague time, then agrees to the suggested slot | `move`: Customer asked for 2 PM - 4 PM, which had a free technician | No | Pass |
| 5 | Asks for a slot that is already full | `move`: 11 AM - 1 PM was full and the customer chose 2 PM - 4 PM, which had a free technician | No | Pass |
| 6 | Reports a burning smell from the appliance | `hold_slot_for_human`: Possible danger reported: "There is a burning smell coming from it" | Yes, urgent | Pass |
| 7 | Asks "How much will the repair cost?" | `answer_question`: Question not in the FAQ: "How much will the repair cost?"<br>`keep`: Customer confirmed 11 AM - 1 PM | Yes | Pass |
| 8 | Says "Do not call me again" | `hold_slot_for_human`: Customer asked not to be called again | Yes | Pass |
| 9 | Extra: Hindi replies and a question the FAQ can answer | `keep`: Customer confirmed 2 PM - 4 PM | No | Pass |

## Case 1: Presses 7, twice

- **Agent:** Hello Asha, this is the repair service about your refrigerator visit, 9 AM - 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 7
- **Agent:** Sorry, that is not one of the choices.
- **Agent:** Hello Asha, this is the repair service about your refrigerator visit, 9 AM - 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 7
- **Agent:** Thank you. A team member will contact you to settle this.

Final visit status: `on_hold`

## Case 2: Does not answer, two calls

- **Agent:** Hello Charu, this is the repair service about your air conditioner visit, 2 PM - 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)
- **Agent:** Hello Charu, this is the repair service about your air conditioner visit, 2 PM - 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** (no answer)

Final visit status: `on_hold`

## Case 3: Presses 1, then says "Actually, I will not be home"

- **Agent:** Hello Esha, this is the repair service about your refrigerator visit, 9 AM - 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, I need a few details for the technician.
- **Agent:** What is the problem with your refrigerator?
- **Customer:** Actually, I will not be home
- **Agent:** No problem, we will not come at that time. Would another time tomorrow suit you? Open: 2 PM - 4 PM, 4 PM - 6 PM.
- **Customer:** (no answer)
- **Agent:** Thank you. A team member will contact you to settle this.

Final visit status: `needs_new_date`

## Case 4: Says "Come sometime after lunch, maybe" and stays unsure

- **Agent:** Hello Hari, this is the repair service about your dishwasher visit, 9 AM - 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure, let us find a new time. I need a few details first.
- **Agent:** What is the problem with your dishwasher?
- **Customer:** It does not drain water
- **Agent:** Which landmark is near your home?
- **Customer:** Near City Park
- **Agent:** Which time suits you tomorrow? These are open: 9 AM - 11 AM, 2 PM - 4 PM, 4 PM - 6 PM.
- **Customer:** Come sometime after lunch, maybe
- **Agent:** Is 2 PM - 4 PM tomorrow fine for you?
- **Customer:** I am not sure
- **Agent:** Thank you. A team member will contact you to settle this.

Final visit status: `on_hold`

## Case 4b: Same vague time, then agrees to the suggested slot

- **Agent:** Hello Hari, this is the repair service about your dishwasher visit, 9 AM - 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure, let us find a new time. I need a few details first.
- **Agent:** What is the problem with your dishwasher?
- **Customer:** It does not drain water
- **Agent:** Which landmark is near your home?
- **Customer:** Near City Park
- **Agent:** Which time suits you tomorrow? These are open: 9 AM - 11 AM, 2 PM - 4 PM, 4 PM - 6 PM.
- **Customer:** Come sometime after lunch, maybe
- **Agent:** Is 2 PM - 4 PM tomorrow fine for you?
- **Customer:** Yes, that is fine
- **Agent:** Your visit is set for tomorrow, 2 PM - 4 PM. Thank you.

Final visit status: `moved`

## Case 5: Asks for a slot that is already full

- **Agent:** Hello Jatin, this is the repair service about your refrigerator visit, 4 PM - 6 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 3
- **Agent:** Sure, let us find a new time. I need a few details first.
- **Agent:** What is the problem with your refrigerator?
- **Customer:** The freezer is not cooling
- **Agent:** Which landmark is near your home?
- **Customer:** Opposite the post office
- **Agent:** Which time suits you tomorrow? These are open: 2 PM - 4 PM, 4 PM - 6 PM.
- **Customer:** 11 AM to 1 PM please
- **Agent:** Sorry, 11 AM - 1 PM is already full. These are open: 2 PM - 4 PM, 4 PM - 6 PM. Which one suits you?
- **Customer:** Then 2 to 4 PM
- **Agent:** Your visit is set for tomorrow, 2 PM - 4 PM. Thank you.

Final visit status: `moved`

## Case 6: Reports a burning smell from the appliance

- **Agent:** Hello Farhan, this is the repair service about your geyser visit, 11 AM - 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, I need a few details for the technician.
- **Agent:** What is the problem with your geyser?
- **Customer:** There is a burning smell coming from it
- **Agent:** Please stop using the appliance. If it is safe, switch it off at the main switch and stay away from it. I am passing this to our team as urgent.

Final visit status: `on_hold`

## Case 7: Asks "How much will the repair cost?"

- **Agent:** Hello Indu, this is the repair service about your air conditioner visit, 11 AM - 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** 1
- **Agent:** Thank you, I need a few details for the technician.
- **Agent:** What is the problem with your air conditioner?
- **Customer:** It is not cooling
- **Agent:** Which landmark is near your home?
- **Customer:** How much will the repair cost?
- **Agent:** I do not have that answer. I have passed your question to our team, and they will contact you.
- **Agent:** Which landmark is near your home?
- **Customer:** Near the bus stand
- **Agent:** Is 11 AM - 1 PM tomorrow fine for you?
- **Customer:** Yes
- **Agent:** Your visit is set for tomorrow, 11 AM - 1 PM. Thank you.

Final visit status: `confirmed`

## Case 8: Says "Do not call me again"

- **Agent:** Hello Dev, this is the repair service about your microwave visit, 4 PM - 6 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
- **Customer:** Do not call me again
- **Agent:** Understood. We will not call you again. Sorry for the trouble.

Final visit status: `on_hold`

## Case 9: Extra: Hindi replies and a question the FAQ can answer

- **Agent:** नमस्ते Gita, यह रिपेयर सर्विस से आपकी washing machine विज़िट (2 PM - 4 PM) के बारे में कॉल है। कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।
- **Customer:** 1
- **Agent:** धन्यवाद, टेक्नीशियन के लिए कुछ जानकारी चाहिए।
- **Agent:** आपकी washing machine में क्या समस्या है?
- **Customer:** मशीन से पानी लीक हो रहा है
- **Agent:** आपके घर के पास कौन सी जानी-पहचानी जगह है?
- **Customer:** शिव मंदिर के पास
- **Agent:** क्या कल 2 PM - 4 PM का समय ठीक है?
- **Customer:** क्या मैं UPI से पेमेंट कर सकता हूँ?
- **Agent:** You can pay by cash, UPI or card after the visit.
- **Agent:** क्या कल 2 PM - 4 PM का समय ठीक है?
- **Customer:** हाँ, ठीक है
- **Agent:** आपकी विज़िट कल 2 PM - 4 PM के लिए तय है। धन्यवाद।

Final visit status: `confirmed`
