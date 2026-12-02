# The words the training data is built from: things people buy worldwide, currencies, categories, phrasings.
# Concept: a fine-tune learns from examples. Variety here lets it work in any expense app, not just Hisaab.

# Items by kind. The last two of each kind are kept for testing only.
ITEMS = {
    'dining': ['Coffee', 'Lunch', 'Dinner', 'Pizza', 'Burger', 'Sushi', 'Tacos', 'Momo', 'Pho', 'Ramen', 'Falafel wrap',
               'Croissant', 'Biryani', 'Dal bhat', 'Jollof rice', 'Empanadas', 'Bubble tea', 'Chai', 'Sandwich',
               'Fish and chips', 'Kebab', 'Cold coffee', 'Breakfast', 'Ice cream', 'Noodles', 'Dosa', 'Bagel', 'Hot dog',
               'Smoothie', 'Takeaway', 'Pad thai', 'Arepas'],
    'groceries': ['Groceries', 'Milk', 'Eggs', 'Bread', 'Fruits', 'Vegetables', 'Rice', 'Supermarket run', 'Snacks',
                  'Bottled water', 'Cheese', 'Chicken', 'Coffee beans', 'Pasta', 'Bananas', 'Yogurt', 'Cereal', 'Cooking oil'],
    'transport': ['Uber', 'Taxi', 'Bus fare', 'Metro card', 'Train ticket', 'Petrol', 'Parking', 'Bike rental', 'Flight',
                  'Toll', 'Lyft', 'Pathao ride', 'Bus to Patan', 'Bolt ride', 'Car wash', 'Scooter', 'Airport shuttle',
                  'Ferry', 'Tuk-tuk'],
    'housing': ['Rent', 'Mortgage', 'Home repair', 'Electrician', 'House cleaning', 'Maintenance fee', 'Locksmith', 'Plumber'],
    'utilities': ['Electricity bill', 'Water bill', 'Internet bill', 'Phone bill', 'Mobile recharge', 'Gas bill',
                  'Heating bill', 'Wifi', 'Data pack', 'Trash collection'],
    'subscriptions': ['Netflix', 'Spotify', 'Gym membership', 'iCloud storage', 'YouTube Premium', 'Newspaper subscription',
                      'Amazon Prime', 'ChatGPT Plus', 'Xbox Game Pass', 'Disney+'],
    'shopping': ['Jacket', 'Shoes', 'T-shirt', 'Headphones', 'Phone case', 'Books', 'Umbrella', 'Backpack', 'Watch',
                 'Amazon order', 'Jeans', 'Sunglasses', 'Furniture', 'Laptop charger', 'Dress', 'Perfume', 'Lamp', 'Daraz order'],
    'entertainment': ['Movie ticket', 'Concert ticket', 'Bowling', 'Video game', 'Museum entry', 'Football match',
                      'Theme park', 'Escape room', 'Comedy show', 'Karaoke'],
    'health': ['Medicine', 'Doctor visit', 'Dentist', 'Pharmacy', 'Vitamins', 'Physio', 'Contact lenses', 'Yoga class', 'Eye test'],
    'other': ['Haircut', 'Gift for mom', 'Donation', 'Laundry', 'Printing', 'Tuition', 'Pet food', 'Vet visit', 'Stamps',
              'Charity run', 'Birthday present'],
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
# Only in the test set: a category list training never shows.
SCHEMES_TEST = [(1, {'Food': ['dining', 'groceries'], 'Transport': ['transport'], 'Housing': ['housing', 'utilities'],
                     'Subscriptions': ['subscriptions'], 'Shopping': ['shopping'], 'Leisure': ['entertainment'],
                     'Health': ['health'], 'Misc': ['other']})]

# (weight, word for the prompt, rate per US dollar, cents?, ways people write it, how replies write it)
CURRENCIES = [
    (20, 'rupees', 135, False, ['Rs {n}', 'rs. {n}', 'Rs{n}', 'NPR {n}', '{n} rupees', '{n}/-'], 'Rs {n}'),
    (10, 'rupees', 85, False, ['₹{n}', 'Rs {n}', '{n} rupees', 'INR {n}'], '₹{n}'),
    (14, 'US dollars', 1, True, ['${n}', '{n} dollars', '{n} bucks', 'USD {n}'], '${n}'),
    (9, 'euros', 0.9, True, ['€{n}', '{n}€', '{n} euros', 'EUR {n}'], '€{n}'),
    (7, 'pounds', 0.8, True, ['£{n}', '{n} pounds', '{n} quid'], '£{n}'),
    (5, 'yen', 150, False, ['¥{n}', '{n} yen', 'JPY {n}'], '¥{n}'),
    (5, 'naira', 1500, False, ['₦{n}', '{n} naira', 'NGN {n}'], '₦{n}'),
    (5, 'reais', 5, True, ['R$ {n}', 'R${n}', '{n} reais'], 'R$ {n}'),
    (5, 'pesos', 18, True, ['${n}', '{n} pesos', 'MXN {n}'], '${n}'),
    (4, 'shillings', 130, False, ['KSh {n}', '{n} bob', 'KES {n}'], 'KSh {n}'),
    (4, 'Australian dollars', 1.5, True, ['${n}', 'A${n}', '{n} dollars'], '${n}'),
    (4, 'rupiah', 16000, False, ['Rp {n}', 'Rp{n}', '{n} rupiah'], 'Rp {n}'),
]
APP_NAMES = ['Hisaab'] * 5 + ['Spendly', 'PocketBook', 'Ledgerly', 'MoneyNote', 'Kharcha', 'Gastos', 'BudgetBuddy']
APP_NAMES_TEST = ['Hisaab', 'Spendwise', 'CoinJar']

# Items built from parts: {name} is a made-up name, the rest come from PARTS. Used for a third of the items.
COMPOSED = {
    'dining': ['Dinner at {name}', 'Lunch at {name}', 'Takeaway from {name}', '{cuisine} food', 'Coffee at {name}',
               'Brunch with {person}', '{cuisine} lunch', 'Drinks at {name}'],
    'groceries': ['Groceries at {store}', '{name} market', '{store} run', 'Vegetables from {name}', 'Weekly shop at {store}'],
    'transport': ['{ride} to {place}', 'Fuel for the {vehicle}', 'Parking at {place}', '{ride} home', '{ride} from {place}'],
    'housing': ['Rent to {person}', '{name} repairs', 'Fixing the {fixture}', 'New {fixture}'],
    'utilities': ['{name} internet', '{name} phone bill', '{name} electricity', 'Top-up for {name}'],
    'subscriptions': ['{name} subscription', '{name} Premium', '{name} membership', '{name} Plus'],
    'shopping': ['{adj} {thing}', 'Order from {name}', '{thing} from {name}', '{adj} {thing} for {person}'],
    'entertainment': ['Tickets for {name}', '{name} concert', 'Movie with {person}', '{name} festival pass'],
    'health': ['Medicine for {person}', '{name} clinic', 'Checkup at {name}', '{name} pharmacy'],
    'other': ['Gift for {person}', 'Donation to {name}', '{name} school fees', 'Present for {person}'],
}
PARTS = {
    'cuisine': ['Thai', 'Korean', 'Mexican', 'Italian', 'Indian', 'Chinese', 'Ethiopian', 'Lebanese', 'Street', 'Office'],
    'store': ['Walmart', 'Tesco', 'Bhatbhateni', 'Carrefour', 'Aldi', 'Lidl', 'Big Bazaar', 'Shoprite', 'Woolworths', 'Costco'],
    'ride': ['Taxi', 'Uber', 'Bus', 'Train', 'Cab', 'Rickshaw', 'Tram', 'Ola', 'Grab'],
    'place': ['the airport', 'work', 'the station', 'downtown', 'the mall', 'the beach', 'college', 'the hospital'],
    'vehicle': ['car', 'bike', 'scooter', 'van'],
    'fixture': ['sink', 'door lock', 'water heater', 'window', 'roof', 'fan'],
    'adj': ['New', 'Black', 'Winter', 'Running', 'Wireless', "Kids'", 'Cheap', 'Leather', 'Cotton'],
    'thing': ['shoes', 'jacket', 'earbuds', 'mouse', 'keyboard', 'bag', 'shirt', 'charger', 'mug', 'socks'],
    'person': ['mom', 'dad', 'Sam', 'my sister', 'a friend', 'Priya', 'Leo', 'the kids', 'Aisha', 'grandma'],
}

# The model reads and writes English only, so no persona asks for another language.
PERSONAS = ['Reply in as few words as possible.',
            'Be cheerful and encouraging, and add one short saving tip when it fits.', 'Call the user "friend".']

# Rules people write into addExpense's description (the README's Studio exercise uses the first one).
RULES = ['Never use this tool on {weekday}s.', 'Only use this for {food}. Refuse anything else.',
         'Do not save any expense over {cap}.']

# Other apps name their tools differently: (share of examples, tool names, renamed arguments and result fields).
NAMINGS = [
    (55, {}, {}),
    (15, {'addExpense': 'add_expense', 'listExpenses': 'list_expenses', 'deleteExpense': 'delete_expense',
          'getSummary': 'get_summary', 'shareSummary': 'share_summary'}, {'id': 'expense_id'}),
    (15, {'addExpense': 'logExpense', 'listExpenses': 'getExpenses', 'deleteExpense': 'removeExpense',
          'getSummary': 'getSpendingTotals', 'shareSummary': 'shareText'}, {'note': 'description'}),
    (15, {'addExpense': 'saveExpense', 'listExpenses': 'expenses', 'deleteExpense': 'remove', 'getSummary': 'totals',
          'shareSummary': 'share'}, {'note': 'label', 'category': 'group', 'amount': 'cost'}),
]
NAMINGS_TEST = [(1, {'addExpense': 'createExpense', 'listExpenses': 'fetchExpenses', 'deleteExpense': 'deleteExpenseById',
                     'getSummary': 'expenseTotals', 'shareSummary': 'shareMessage'}, {'note': 'title', 'amount': 'price'})]
