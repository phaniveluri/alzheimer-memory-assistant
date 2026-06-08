import joblib

model = joblib.load("memory_classifier.pkl")

while True:
    text = input("Enter sentence: ")

    prediction = model.predict([text])[0]
    print("Decision:", prediction)

    if prediction == "store":
        with open("memories.txt", "a") as file:
            file.write(text + "\n")
        print("Saved to memories.txt")