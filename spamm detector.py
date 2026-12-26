import math
import re
from collections import Counter


# 1. TRAINING DATA
# Each item contains a message and its correct label: "spam" or "ham".

TRAINING_DATA = [
    # Spam messages
    ("You won a free gift card. Click now to claim your prize", "spam"),
    ("Congratulations you have won a cash prize", "spam"),
    ("Urgent verify your bank account immediately", "spam"),
    ("Get a free loan today with no documents", "spam"),
    ("Limited offer buy now and get huge discount", "spam"),
    ("Claim your free reward before it expires", "spam"),
    ("Earn money fast from home. Register now", "spam"),
    ("Your account is blocked. Click this link to verify", "spam"),
    ("You are selected for a lucky draw. Send your details", "spam"),
    ("Win an iPhone today. Limited time offer", "spam"),
    ("Get cheap products at the lowest price. Order now", "spam"),
    ("Your payment failed. Update your card details now", "spam"),
    ("Free entry in the lottery. Text WIN now", "spam"),
    ("Congratulations winner. Claim your cash reward", "spam"),
    ("Act now to get 90 percent off. Offer ends today", "spam"),
    ("Work from home and earn thousands every week", "spam"),
    ("Your subscription expired. Pay now to avoid closure", "spam"),
    ("You have an unclaimed prize. Confirm your details", "spam"),
    ("Exclusive deal. Buy one get one free", "spam"),
    ("Urgent action required. Verify your password now", "spam"),
    ("Get a guaranteed bonus when you sign up today", "spam"),
    ("Your parcel is on hold. Pay a small delivery fee", "spam"),
    ("You won a vacation. Call now to claim it", "spam"),
    ("Make instant money with this amazing opportunity", "spam"),

    # Normal messages (ham)
    ("Hi are we meeting for lunch tomorrow", "ham"),
    ("Please send me the notes from today's lecture", "ham"),
    ("Can you share the assignment deadline", "ham"),
    ("Happy birthday. Have a wonderful day", "ham"),
    ("The project meeting is on Monday at ten", "ham"),
    ("Do not forget to submit your practical file", "ham"),
    ("I will reach home by seven", "ham"),
    ("Thanks for helping me with the Python code", "ham"),
    ("Our college fest rehearsal starts at four", "ham"),
    ("Could you share the presentation slides", "ham"),
    ("Mom called. Please call her back", "ham"),
    ("The exam timetable is on the college portal", "ham"),
    ("Let's study together this weekend", "ham"),
    ("The library books are due on Thursday", "ham"),
    ("Good morning. Have a great day", "ham"),
    ("I sent you the machine learning notes", "ham"),
    ("Are you coming to the club meeting today", "ham"),
    ("Please review the report and share feedback", "ham"),
    ("Dinner at my place on Saturday", "ham"),
    ("The bus will leave at eight in the morning", "ham"),
    ("Can we reschedule our call to tomorrow", "ham"),
    ("Thank you for attending the workshop", "ham"),
    ("I am running late. Start the meeting without me", "ham"),
    ("Did you finish the database assignment", "ham"),
]


# 2. TEXT PREPROCESSING
# Make words lowercase and remove punctuation.

def tokenize(message):
    return re.findall(r"[a-z]+", message.lower())


# 3. NAIVE BAYES CLASSIFIER

class NaiveBayesSpam:

    def __init__(self, alpha=1):
        self.alpha = alpha
        self.word_counts = {}
        self.total_words = {}
        self.message_counts = {}
        self.vocabulary = set()
        self.total_messages = 0

    def train(self, training_data):
        # Create a word counter for each category.
        for category in ("spam", "ham"):
            self.word_counts[category] = Counter()
            self.total_words[category] = 0
            self.message_counts[category] = 0

        # Count messages and words in each category.
        for message, label in training_data:
            words = tokenize(message)

            self.message_counts[label] += 1
            self.word_counts[label].update(words)
            self.total_words[label] += len(words)
            self.vocabulary.update(words)

        self.total_messages = len(training_data)

    def predict_proba(self, message):
        words = tokenize(message)
        vocabulary_size = len(self.vocabulary)
        log_scores = {}

        for category in ("spam", "ham"):
            # Prior probability: how common this category is.
            prior = self.message_counts[category] / self.total_messages
            score = math.log(prior)

            # Laplace smoothing prevents a zero probability.
            denominator = (
                self.total_words[category]
                + self.alpha * vocabulary_size
            )

            for word in words:
                count = self.word_counts[category][word]
                probability = (count + self.alpha) / denominator
                score += math.log(probability)

            log_scores[category] = score

        # Convert log scores into probabilities safely.
        highest_score = max(log_scores.values())
        spam_score = math.exp(log_scores["spam"] - highest_score)
        ham_score = math.exp(log_scores["ham"] - highest_score)
        total_score = spam_score + ham_score

        return {
            "spam": spam_score / total_score,
            "ham": ham_score / total_score
        }

    def predict(self, message):
        probabilities = self.predict_proba(message)

        if probabilities["spam"] >= probabilities["ham"]:
            return "SPAM"
        return "HAM"


# 4. TRAIN THE MODEL

model = NaiveBayesSpam(alpha=1)
model.train(TRAINING_DATA)


# 5. CHECK THE MODEL ON SAMPLE MESSAGES

TEST_DATA = [
    ("Congratulations! Claim your free prize now", "spam"),
    ("Urgent, verify your bank account immediately", "spam"),
    ("Earn money from home. Register today", "spam"),
    ("Get a huge discount. Buy now", "spam"),
    ("Please send me the lecture notes", "ham"),
    ("Are we meeting for lunch tomorrow", "ham"),
    ("The assignment is due on Friday", "ham"),
    ("Thank you for helping me with the project", "ham"),
]

correct = 0

print("=" * 45)
print("          SPAM EMAIL DETECTOR")
print("=" * 45)
print("\nMODEL TEST RESULTS\n")

for message, actual_label in TEST_DATA:
    predicted_label = model.predict(message)

    if predicted_label.lower() == actual_label:
        correct += 1

    print("Message:", message)
    print("Actual:", actual_label.upper())
    print("Predicted:", predicted_label)
    print("-" * 45)

accuracy = (correct / len(TEST_DATA)) * 100
print("Test accuracy: {:.2f}% ({}/{})".format(
    accuracy, correct, len(TEST_DATA)
))


# 6. TEST YOUR OWN MESSAGE

print("\nNow test your own message!")
print("Type 'exit' to close the program.")

while True:
    user_message = input("\nEnter a message: ").strip()

    if user_message.lower() == "exit":
        print("Thank you for using Spam Email Detector!")
        break

    if not user_message:
        print("Please enter a message first.")
        continue

    result = model.predict(user_message)
    probabilities = model.predict_proba(user_message)

    print("\nResult:", result)
    print("Spam probability: {:.2f}%".format(
        probabilities["spam"] * 100
    ))
    print("Ham probability: {:.2f}%".format(
        probabilities["ham"] * 100
    ))





