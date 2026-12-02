# What users type, as building blocks: openers, requests and endings combine into thousands of wordings.
# Concept: a small model copies patterns. Many patterns teach the task; a few teach the sentences.

# Requests are (style, template). Style s = a statement ("spent 800 on tea"), i = an instruction ("add tea 800"),
# q = a question. {item} {amt} {when} are filled in; an empty {when} disappears with its spaces.
ADD_TRAIN = [
    ('s', 'spent {amt} on {item}{when}'), ('s', 'i spent {amt} on {item}{when}'), ('s', '{item} {amt}'),
    ('s', '{item} {amt}{when}'), ('s', '{amt} {item}'), ('s', '{amt} on {item}{when}'), ('s', 'paid {amt} for {item}{when}'),
    ('s', 'i paid {amt} for {item}{when}'), ('s', 'bought {item} for {amt}{when}'), ('s', 'i bought {item} for {amt}{when}'),
    ('s', '{item} cost me {amt}{when}'), ('s', '{item} cost {amt}'), ('s', '{item} - {amt}'), ('s', '{item}: {amt}'),
    ('s', '{item}, {amt}{when}'), ('s', 'had {item} for {amt}{when}'), ('s', 'got {item} for {amt}{when}'),
    ('s', '{when} spent {amt} on {item}'), ('s', '{when} i paid {amt} for {item}'), ('s', '{when} {item} {amt}'),
    ('s', 'just spent {amt} on {item}'), ('s', 'dropped {amt} on {item}{when}'), ('s', 'paid for {item}, {amt}'),
    ('s', '{amt} spent on {item}{when}'), ('s', '{item} came to {amt}{when}'), ('s', 'my {item} was {amt}{when}'),
    ('s', '{item} for {amt}'), ('s', 'spent {amt} for {item}'), ('s', 'blew {amt} on {item}{when}'),
    ('s', 'shelled out {amt} for {item}'), ('s', '{amt} went on {item}{when}'), ('s', 'paid {amt} {item}'),
    ('i', 'add {item} {amt}'), ('i', 'add {amt} for {item}{when}'), ('i', 'log {amt} {item}'), ('i', 'log {item} {amt}{when}'),
    ('i', 'Add an expense: {item}, {amt}{when}'), ('i', 'record {item} {amt}'), ('i', 'save {item} for {amt}'),
    ('i', 'put {amt} for {item}{when}'), ('i', 'track {item} {amt}'), ('i', 'add expense {item} {amt}'),
    ('i', 'new expense: {item} {amt}'), ('i', 'enter {item}, {amt}{when}'), ('i', 'add {amt} {item} to my expenses'),
    ('i', 'write down {item} {amt}'),
]
ADD_TEST = [
    ('s', 'just paid {amt} for {item}{when}'), ('s', '{item} was {amt}{when}'), ('i', 'note down {item}, {amt}{when}'),
    ('i', 'record {amt} spent on {item}{when}'), ('s', 'got {item}, it was {amt}'), ('i', 'add in {item}, {amt}'),
    ('s', 'paid out {amt} on {item}{when}'), ('s', '{item} set me back {amt}{when}'), ('i', 'jot down {amt} for {item}'),
]
OPENERS = {'s': ['hey ', 'so ', 'ok so ', 'fyi ', 'hi, ', 'um '], 'i': ['please ', 'can you ', 'could you ', 'pls ', 'hey, '],
           'q': ['hey, ', 'quick question: ', 'so ', 'hi, ']}
ENDINGS = ['.', '!', ' please', ' pls', ' thanks', ' thx', ' :)']

MISSING_AMOUNT = ['i bought {item}', 'add {item}', 'spent money on {item}{when}', 'paid for {item}', '{item}', 'log {item}',
                  'had {item}{when}', 'add an expense for {item}', 'got {item}{when}', 'i paid for {item}{when}',
                  'put down {item}', 'record my {item}']
MISSING_ITEM = ['spent {amt}', 'paid {amt}{when}', 'add {amt}', 'i spent {amt} today', 'log {amt}', '{amt}',
                'add an expense of {amt}', 'just paid {amt}', 'record {amt}{when}', 'i used {amt}']

LIST = ['show my expenses', 'list everything', 'what have i spent on?', 'show me what i bought', 'list my expenses',
        'what did i spend on recently?', 'show all my spending', 'what are my last expenses?', 'show my recent expenses',
        'what did i buy?', 'list all expenses', 'let me see my expenses', 'show me everything i spent on',
        'my expenses', 'what have i bought lately?', 'list my spending', 'what are my expenses?', 'open my expense list',
        'can i see my expenses?', 'display my expenses']
LIST_CATEGORY = ['show my {cat} expenses', 'list {cat} spending', 'what did i spend on {cat}?', '{cat} expenses please',
                 'list my {cat} expenses', 'show {cat}', 'what are my {cat} expenses?', 'only {cat} expenses',
                 'expenses in {cat}', 'show me the {cat} ones']
SUMMARY = ['how much have i spent?', 'total spending', "what's my total?", 'how much did i spend in total?',
           'how much money have i used?', 'give me a summary', 'how much did i spend on {cat}?', 'total so far?',
           'how much have i spent overall?', 'sum up my spending', "what's my spending total?", 'how much on {cat}?',
           'total for {cat}', 'how much have i spent on {cat} so far?', 'what have i spent altogether?',
           'spending summary please', 'how much did {cat} cost me?', 'what does my spending add up to?',
           'how much went on {cat}?', 'overall total?']
# Totals for one day: the day words go to getSummary as said.
DAYS = [('today', 'today'), ('yesterday', 'yesterday'), ('day before yesterday', 'day before yesterday'),
        ('2 days ago', '2 days ago'), ('on monday', 'monday'), ('last friday', 'last friday'), ('on 28 nov', '28 nov'),
        ('on 3 march', '3 march'), ('4 days ago', '4 days ago'), ('on saturday', 'saturday'), ('on jan 14', 'jan 14')]
SUMMARY_DAY = ['how much did i spend {day}?', 'total {day}', 'spending {day}?', 'how much went out {day}?',
               'total spent {day}', 'what was my total {day}?', 'how much {day}?', "what's the damage {day}?",
               'sum of {day}', 'how much did i use {day}?']

DELETE = ['delete the {item} one', 'remove {item}', 'delete {item}', 'remove the {item} expense', 'delete the {item} from {day}',
          'get rid of the {item}', 'take off {item}', 'delete my {item} expense', 'remove the {item} from {day}',
          'erase {item}', 'cancel the {item} expense', 'scrap the {item} one', 'drop {item} from my list',
          'that {item} was a mistake, delete it', 'undo {item}']
DELETE_LAST = ['delete my last expense', 'undo the last one', 'remove the last thing i added', 'delete the latest expense',
               'remove my most recent expense', 'undo that last expense']

SHARE_TOTAL = ['share my spending with my friend', 'send my total to sam', 'share a summary of my expenses', 'share my total',
               'send my spending summary to my partner', 'share how much i spent', 'can you share my totals?',
               'send a summary to my roommate', 'share my expenses report', 'send my total to mum']
SHARE_TEXT = ['share this: {text}', 'send this to my friend: {text}', 'share "{text}"', 'send this message: {text}',
              'share the text {text}']
SHARE_LINES = ["let's split the dinner bill", 'I paid for the taxi, you get lunch', 'Rent is due on Friday',
               'I owe you for the tickets', 'Groceries are on me this week', "Don't forget the electricity bill"]

# Small talk: short, fixed replies, so the model learns when not to call a tool rather than how to chat.
GREET = "Hi! Tell me what you spent and I'll add it."
THANKS = "You're welcome!"
SKILLS = 'I can add, list, total and delete your expenses. Just tell me what you spent.'
ONLY = 'I can only help with your expenses.'
EDIT = "I can't edit expenses. Delete it and add it again with the new amount."
ADVICE = "I can't give money advice, but I can show you what you've spent."
CHAT = [('hi', GREET), ('hello', GREET), ('hey', GREET), ('good morning', GREET), ('hey there', GREET), ('yo', GREET),
        ('thanks', THANKS), ('thank you!', THANKS), ('thanks a lot', THANKS), ('cheers', THANKS), ('ty', THANKS),
        ('ok', 'Okay.'), ('cool', 'Okay.'), ('got it', 'Okay.'), ('nice', 'Okay.'), ('bye', 'Bye!'), ('see you', 'Bye!'),
        ('what can you do?', SKILLS), ('help', SKILLS), ('how does this work?', SKILLS), ('who are you?', SKILLS),
        ("what's the weather today?", ONLY), ('tell me a joke', ONLY), ('write me a poem', ONLY), ("who's the president?", ONLY),
        ('what time is it?', ONLY), ('translate hello to french', ONLY), ('can you book a taxi?', ONLY),
        ('order me a pizza', ONLY), ('recommend a movie', ONLY), ('what is 25 times 4?', ONLY),
        ('change the coffee price to 5', EDIT), ('edit my last expense', EDIT), ('rename the taxi expense', EDIT),
        ('fix the amount on lunch', EDIT), ('is 50 too much for dinner?', ADVICE), ('how can i save money?', ADVICE),
        ('should i buy a new phone?', ADVICE), ('am i spending too much?', ADVICE), ('give me a budget plan', ADVICE),
        ('what should i invest in?', ADVICE)]
CHAT_TEST = [('hiya', GREET), ('much appreciated', THANKS), ('alright', 'Okay.'), ('what are you for?', SKILLS),
             ('sing me a song', ONLY), ('book me a flight', ONLY), ('update the bus fare to 3', EDIT),
             ('is rent too expensive?', ADVICE), ('good evening', GREET), ('what is the capital of peru?', ONLY)]
