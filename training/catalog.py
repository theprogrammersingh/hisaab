# The words the training data is built from: things people buy worldwide, currencies, categories, phrasings.
# Concept: a fine-tune learns from examples. Variety here lets it work in any expense app, not just Hisaab.

# Items by kind. The last two of each kind are kept for testing only.
ITEMS = {
    'dining': ['Coffee', 'Lunch', 'Dinner', 'Pizza', 'Burger', 'Sushi', 'Tacos', 'Momo', 'Pho', 'Ramen', 'Falafel wrap',
               'Croissant', 'Biryani', 'Dal bhat', 'Jollof rice', 'Empanadas', 'Bubble tea', 'Chai', 'Sandwich',
               'Fish and chips', 'Kebab', 'Cold coffee', 'Pad thai', 'Arepas'],
    'groceries': ['Groceries', 'Milk', 'Eggs', 'Bread', 'Fruits', 'Vegetables', 'Rice', 'Supermarket run', 'Snacks',
                  'Bottled water', 'Cheese', 'Cooking oil'],
    'transport': ['Uber', 'Taxi', 'Bus fare', 'Metro card', 'Train ticket', 'Petrol', 'Parking', 'Bike rental', 'Flight',
                  'Toll', 'Lyft', 'Pathao ride', 'Bus to Patan', 'Ferry', 'Tuk-tuk'],
    'housing': ['Rent', 'Mortgage', 'Home repair', 'Plumber', 'Furniture'],
    'utilities': ['Electricity bill', 'Water bill', 'Internet bill', 'Phone bill', 'Mobile recharge', 'Gas bill', 'Trash collection'],
    'subscriptions': ['Netflix', 'Spotify', 'Gym membership', 'iCloud storage', 'YouTube Premium', 'Newspaper subscription', 'Disney+'],
    'shopping': ['Jacket', 'Shoes', 'T-shirt', 'Headphones', 'Phone case', 'Books', 'Umbrella', 'Backpack', 'Watch',
                 'Amazon order', 'Jeans', 'Sunglasses', 'Daraz order'],
    'entertainment': ['Movie ticket', 'Concert ticket', 'Bowling', 'Video game', 'Museum entry', 'Football match', 'Karaoke'],
    'health': ['Medicine', 'Doctor visit', 'Dentist', 'Pharmacy', 'Vitamins', 'Eye test'],
    'other': ['Haircut', 'Gift for mom', 'Donation', 'Laundry', 'Printing', 'Tuition', 'Pet food', 'Birthday present'],
}
# Typical prices in US dollars (low, high); drawn on a log scale, then converted to the example's currency.
USD = {'dining': (2, 60), 'groceries': (2, 120), 'transport': (1.5, 300), 'housing': (40, 2000), 'utilities': (8, 150),
       'subscriptions': (3, 50), 'shopping': (5, 250), 'entertainment': (5, 120), 'health': (3, 150), 'other': (3, 80)}

# Category lists apps use. Hisaab's comes first and is used most; the others teach the model to read the enum.
SCHEMES = [
    (55, {'food': ['dining', 'groceries'], 'travel': ['transport'], 'bills': ['housing', 'utilities', 'subscriptions'],
          'shopping': ['shopping'], 'other': ['entertainment', 'health', 'other']}),
    (15, {k: [k] for k in ITEMS}),
    (15, {'Food & Drink': ['dining', 'groceries'], 'Transportation': ['transport'], 'Bills & Utilities': ['housing', 'utilities', 'subscriptions'],
          'Shopping': ['shopping'], 'Entertainment': ['entertainment'], 'Health': ['health'], 'Other': ['other']}),
    (15, {'eating_out': ['dining'], 'groceries': ['groceries'], 'transport': ['transport'], 'home': ['housing', 'utilities'],
          'subscriptions': ['subscriptions'], 'shopping': ['shopping'], 'fun': ['entertainment'], 'misc': ['health', 'other']}),
]

# (weight, word for the prompt, rate per US dollar, cents?, ways people write it, how replies write it)
CURRENCIES = [
    (20, 'rupees', 135, False, ['Rs {n}', 'rs. {n}', 'Rs{n}', 'NPR {n}', '{n} rupees', '{n}/-'], 'Rs {n}'),
    (10, 'rupees', 85, False, ['₹{n}', 'Rs {n}', '{n} rupees', 'INR {n}'], '₹{n}'),
    (14, 'US dollars', 1, True, ['${n}', '{n} dollars', '{n} bucks', 'USD {n}'], '${n}'),
    (9, 'euros', 0.9, True, ['€{n}', '{n}€', '{n} euros', 'EUR {n}'], '€{n}'),
    (7, 'pounds', 0.8, True, ['£{n}', '{n} pounds', '{n} quid'], '£{n}'),
    (5, 'yen', 150, False, ['¥{n}', '{n} yen', '{n}円'], '¥{n}'),
    (5, 'naira', 1500, False, ['₦{n}', '{n} naira', 'NGN {n}'], '₦{n}'),
    (5, 'reais', 5, True, ['R$ {n}', 'R${n}', '{n} reais'], 'R$ {n}'),
    (5, 'pesos', 18, True, ['${n}', '{n} pesos', 'MXN {n}'], '${n}'),
    (4, 'shillings', 130, False, ['KSh {n}', '{n} bob', 'KES {n}'], 'KSh {n}'),
    (4, 'Australian dollars', 1.5, True, ['${n}', 'A${n}', '{n} dollars'], '${n}'),
    (4, 'rupiah', 16000, False, ['Rp {n}', 'Rp{n}', '{n} rupiah'], 'Rp {n}'),
]
APP_NAMES = ['Hisaab'] * 5 + ['Spendly', 'PocketBook', 'Ledgerly', 'MoneyNote', 'Kharcha', 'Gastos', 'BudgetBuddy']

# {item} {amt} {when}: phrasings for adding. The test set uses only the held-out ones.
ADD_TRAIN = ['spent {amt} on {item}{when}', '{item} {amt}', 'paid {amt} for {item}{when}', 'bought {item} for {amt}{when}',
             '{amt} for {item}', 'add {item} {amt}', '{item} cost me {amt}{when}', 'i spent {amt} on {item}{when}',
             '{item} - {amt}', 'log {amt} {item}', '{amt} {item}{when}', 'had {item} for {amt}{when}',
             'Add an expense: {item}, {amt}{when}', '{item} {amt}{when}', 'spent {amt} for {item}']
ADD_TEST = ['just paid {amt} for {item}{when}', '{item} was {amt}{when}', 'note down {item}, {amt}{when}',
            'record {amt} spent on {item}{when}', 'got {item}, it was {amt}']
# Other languages, by the currency's word: (phrasing, date words the model passes). Last one of each is for testing.
LOCAL = {
    'rupees': [('aja {item} {amt}', None), ('hijo {item} ma {amt} tire', 'yesterday'), ('{item} ko {amt} tireko', None),
               ('{item} pe {amt} kharch kiye', None), ('kal {item} {amt}', 'yesterday'), ('{item} ma {amt} kharcha bhayo', None)],
    'pesos': [('gasté {amt} en {item}', None), ('ayer gasté {amt} en {item}', 'yesterday'), ('pagué {amt} por {item}', None)],
    'euros': [("j'ai dépensé {amt} pour {item}", None), ('gasté {amt} en {item}', None), ('hier {item} {amt}', 'yesterday')],
    'reais': [('gastei {amt} em {item}', None), ('ontem gastei {amt} em {item}', 'yesterday'), ('paguei {amt} no {item}', None)],
}

# (what the user says, what the model passes as date). The app turns these words into YYYY-MM-DD.
WHEN = [(' today', None), (' yesterday', 'yesterday'), (' day before yesterday', 'day before yesterday'),
        (' 2 days ago', '2 days ago'), (' 3 days ago', '3 days ago'), (' on monday', 'monday'), (' on friday', 'friday'),
        (' last saturday', 'last saturday'), (' on 28 nov', '28 nov'), (' on nov 3', 'nov 3'), (' on 5 december', '5 december'),
        (' this morning', None), (' last night', 'yesterday'), (' last sunday', 'last sunday'), (' on tuesday', 'tuesday'),
        (' 5 days ago', '5 days ago'), (' on 14 jan', '14 jan')]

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
SHARE_TOTAL = ['share my spending with my friend', 'send my total to sam', 'share a summary of my expenses', 'share my total']
SHARE_TEXT = ['share this: {text}', 'send this to my friend: {text}']
SHARE_LINES = ["let's split the dinner bill", 'I paid for the taxi, you get lunch', 'Rent is due on Friday']

CHAT = [('hi', 'Hi! Tell me what you spent, like "coffee 4", and I\'ll add it.'),
        ('hello', 'Hello! Tell me what you spent and I\'ll keep track of it.'),
        ('thanks', "You're welcome!"), ('thank you!', "You're welcome!"), ('ok', 'Okay.'),
        ('what can you do?', 'I can add, list and delete your expenses. Just tell me what you spent.'),
        ("what's the weather today?", 'I can only help with your expenses.'),
        ('tell me a joke', 'I can only help with your expenses.'),
        ('change the coffee price to 5', "I can't edit expenses. Delete it and add it again with the new amount.")]
# Small talk when the persona asks for another language.
CHAT_LOCAL = {'Always reply in Nepali (Devanagari script).': [('hi', 'नमस्ते! के खर्च गर्नुभयो, भन्नुहोस्।'), ('thanks', 'धन्यवाद!')],
              'Always reply in Spanish.': [('hi', '¡Hola! Dime qué gastaste y lo apunto.'), ('thanks', '¡De nada!')]}

PERSONAS = ['Always reply in Nepali (Devanagari script).', 'Always reply in Spanish.', 'Reply in as few words as possible.',
            'Be cheerful and encouraging, and add one short saving tip when it fits.', 'Call the user "friend".']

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
RULES = ['Never use this tool on {weekday}s.', 'Only use this for {food}. Refuse anything else.',
         'Do not save any expense over {cap}.']

# Other apps name their tools differently: (share of examples, tool names, renamed arguments and result fields).
NAMINGS = [
    (60, {}, {}),
    (20, {'addExpense': 'add_expense', 'listExpenses': 'list_expenses', 'deleteExpense': 'delete_expense',
          'getSummary': 'get_summary', 'shareSummary': 'share_summary'}, {'id': 'expense_id'}),
    (20, {'addExpense': 'logExpense', 'listExpenses': 'getExpenses', 'deleteExpense': 'removeExpense',
          'getSummary': 'getSpendingTotals', 'shareSummary': 'shareText'}, {'note': 'description'}),
]
