# The words the training data is built from: items people buy in Nepal, ways of saying it, Studio edits.
# Concept: a fine-tune learns from examples. Variety here is what lets it handle phrasings it never saw.

# (note, category, lowest price, highest price). The last two of each category are kept for testing only.
ITEMS = {
    'food': ['Momo', 'Chiya', 'Dal bhat', 'Cold coffee', 'Chowmein', 'Samosa', 'Sel roti', 'Pizza', 'Burger',
             'Lunch', 'Dinner', 'Thukpa', 'Lassi', 'Biryani', 'Juice', 'Milk tea', 'Sekuwa', 'Chatpate',
             'Pani puri', 'Khaja set', 'Groceries', 'Fruits', 'Breakfast', 'Laphing'],
    'travel': ['Bus to Patan', 'Taxi to Thamel', 'Pathao ride', 'inDrive', 'Microbus', 'Petrol', 'Bus ticket to Pokhara',
               'Flight to Pokhara', 'Parking', 'Tempo', 'Taxi to the airport', 'Bus to Bhaktapur', 'Jeep to Mustang'],
    'bills': ['Electricity bill', 'Water bill', 'Internet bill', 'NTC recharge', 'Ncell recharge', 'Rent', 'Wifi',
              'Netflix', 'Phone bill', 'Gas cylinder', 'School fees', 'Gym membership', 'Spotify'],
    'shopping': ['Jacket', 'Shoes', 'T-shirt', 'Daraz order', 'Headphones', 'Phone cover', 'Books', 'Umbrella',
                 'Bag', 'Watch', 'Kurta', 'Sunglasses', 'Dhaka topi'],
    'other': ['Haircut', 'Movie ticket', 'Gift for mom', 'Donation', 'Medicine', 'Doctor visit', 'Laundry',
              'Printing', 'Tuition', 'Temple offering', 'Bike repair'],
}
# Price ranges per category; prices are drawn on a log scale, so small everyday amounts are the most common.
PRICE = {'food': (30, 1500), 'travel': (25, 6000), 'bills': (100, 15000), 'shopping': (150, 9000), 'other': (50, 4000)}


def split_items(test: bool):
    return [(note, cat) for cat, notes in ITEMS.items() for note in (notes[-2:] if test else notes[:-2])]


# {item} {amt} {when}: phrasings for adding. The test set uses only the held-out ones.
ADD_TRAIN = ['spent {amt} on {item}{when}', '{item} {amt}', 'paid {amt} for {item}{when}', 'bought {item} for {amt}{when}',
             '{amt} for {item}', 'add {item} {amt}', '{item} cost me {amt}{when}', 'i spent {amt} on {item}{when}',
             '{item} - {amt}', 'log {amt} {item}', '{amt} {item}{when}', 'had {item} for {amt}{when}',
             'Add an expense: {item}, {amt}{when}', '{item} {amt}{when}', 'spent {amt} for {item}']
ADD_TEST = ['just paid {amt} for {item}{when}', '{item} was {amt}{when}', 'note down {item}, {amt}{when}',
            'record {amt} spent on {item}{when}', 'got {item}, it was {amt}']
# Romanised Nepali: aja = today, hijo = yesterday, ma = on, tire = paid, kharcha = spending.
NEPALI_TRAIN = [('aja {item} {amt}', None), ('hijo {item} ma {amt} tire', 'yesterday'), ('{item} ko {amt} tireko', None),
                ('hijo {item} {amt}', 'yesterday')]
NEPALI_TEST = [('{item} ma {amt} kharcha bhayo', None), ('hijo {item} ko {amt}', 'yesterday')]

# (what the user says, what the model passes as date). The app turns these words into YYYY-MM-DD.
WHEN = [(' today', None), (' yesterday', 'yesterday'), (' day before yesterday', 'day before yesterday'),
        (' 2 days ago', '2 days ago'), (' 3 days ago', '3 days ago'), (' on monday', 'monday'), (' on friday', 'friday'),
        (' last saturday', 'last saturday'), (' on 28 nov', '28 nov'), (' on nov 3', 'nov 3'), (' on 5 december', '5 december'),
        (' last sunday', 'last sunday'), (' on tuesday', 'tuesday'), (' 5 days ago', '5 days ago'), (' on 14 jan', '14 jan')]

MISSING_AMOUNT = ['i bought {item}', 'add {item}', 'spent money on {item}{when}', 'paid for {item}', '{item}']
MISSING_ITEM = ['spent {amt}', 'paid {amt}{when}', 'add {amt}', 'i spent {amt} today']

LIST = ['show my expenses', 'list everything', 'what have i spent on?', 'show me what i bought', 'list my expenses',
        'what did i spend on recently?', 'show all my spending', 'what are my last expenses?']
LIST_CATEGORY = ['show my {cat} expenses', 'list {cat} spending', 'what did i spend on {cat}?', '{cat} expenses please']
SUMMARY = ['how much have i spent?', 'total spending', "what's my total?", 'how much did i spend in total?',
           'how much money have i used?', 'give me a summary', 'how much did i spend on {cat}?']
SUMMARY_DAY = [('how much did i spend today?', 'today'), ('how much did i spend yesterday?', 'yesterday'),
               ("what's today's total?", 'today'), ('total for yesterday', 'yesterday'), ('spending on 28 nov?', '28 nov')]
DELETE = ['delete the {item} one', 'remove {item}', 'delete {item}', 'remove the {item} expense', 'delete the {item} from {day}']
DELETE_LAST = ['delete my last expense', 'undo the last one', 'remove the last thing i added']
SHARE_TOTAL = ['share my spending with my friend', 'send my total to ram', 'share a summary of my expenses', 'share my total']
SHARE_TEXT = ['share this: {text}', 'send this to my friend: {text}']
SHARE_LINES = ["let's split the momo bill", 'I paid for the taxi, you get lunch', 'Rent is due on Friday']

CHAT = [('hi', 'Hi! Tell me what you spent, like "momo 180", and I\'ll add it.'),
        ('hello', 'Hello! Tell me what you spent and I\'ll keep track of it.'),
        ('thanks', "You're welcome!"), ('thank you!', "You're welcome!"), ('ok', 'Okay.'),
        ('what can you do?', 'I can add, list and delete your expenses. Try "momo 180".'),
        ("what's the weather today?", 'I can only help with your expenses.'),
        ('tell me a joke', 'I can only help with your expenses.'),
        ('change the momo price to 200', "I can't edit expenses. Delete it and add it again with the new amount.")]
CHAT_NEPALI = [('hi', 'नमस्ते! के खर्च गर्नुभयो, भन्नुहोस्।'), ('thanks', 'धन्यवाद!')]

PERSONAS = ['Always reply in Nepali (Devanagari script).', 'Reply in as few words as possible.',
            'Be cheerful and encouraging, and add one short saving tip when it fits.', 'Call the user "dai".']

# Studio lets people rewrite descriptions. Plain rewordings, so the model reads them rather than memorising one.
REWORDINGS = {
    'addExpense': ['Add a new expense the user paid for. Ask for the amount if it is missing.',
                   'Records one purchase: how much, what kind, and what it was.'],
    'listExpenses': ['Show the saved expenses, newest first, with their ids.', 'Look up expenses. Needed before deleting one.'],
    'deleteExpense': ['Remove one expense. Needs the id from listExpenses.', 'Deletes an expense by id.'],
    'getSummary': ['Totals worked out by the app: overall and per category, optionally for one day.',
                   'Use for any "how much did I spend" question.'],
    'shareSummary': ['Share a short text with someone through the share sheet.', 'Send text to another app or person.'],
}
# Rules people write into addExpense's description (the README's Studio exercise uses the first one).
RULES = ['Never use this tool on {weekday}s.', 'Only use this for food. Refuse anything else.',
         'Do not save any expense over Rs 5,000.']
