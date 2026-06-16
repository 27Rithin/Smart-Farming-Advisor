from flask import Flask, request, render_template, redirect, url_for
import numpy as np
import pickle

# load model and scalers
model = pickle.load(open('model.pkl', 'rb'))
sc = pickle.load(open('standscaler.pkl', 'rb'))
ms = pickle.load(open('minmaxscaler.pkl', 'rb'))

# create app
app = Flask(__name__)

# ================= LOGIN PAGE =================
@app.route('/')
def login_page():
    return render_template("login.html")


# ================= HANDLE LOGIN =================
@app.route('/login', methods=['POST'])
def login():
    name = request.form['name']
    phone = request.form['phone']
    city = request.form['city']

    print("User:", name, phone, city)

    # after login → go to crop page
    return redirect(url_for('index'))


# ================= CROP INPUT PAGE =================
@app.route('/home')
def index():
    return render_template("index.html")


# ================= PREDICT =================
@app.route("/predict", methods=['POST'])
def predict():
    # get values from form
    N = float(request.form['Nitrogen'])
    P = float(request.form['Phosporus'])
    K = float(request.form['Potassium'])
    temp = float(request.form['Temperature'])
    humidity = float(request.form['Humidity'])
    pH = float(request.form['pH'])
    rainfall = float(request.form['Rainfall'])

    # convert to array
    feature_list = [N, P, K, temp, humidity, pH, rainfall]
    single_pred = np.array(feature_list).reshape(1, -1)

    # scaling
    scaled_features = ms.transform(single_pred)
    final_features = sc.transform(scaled_features)

    # prediction
    prediction = model.predict(final_features)

    # crop dictionary
    crop_dict = {
        1: "Rice", 2: "Maize", 3: "Jute", 4: "Cotton", 5: "Coconut",
        6: "Papaya", 7: "Orange", 8: "Apple", 9: "Muskmelon",
        10: "Watermelon", 11: "Grapes", 12: "Mango", 13: "Banana",
        14: "Pomegranate", 15: "Lentil", 16: "Blackgram",
        17: "Mungbean", 18: "Mothbeans", 19: "Pigeonpeas",
        20: "Kidneybeans", 21: "Chickpea", 22: "Coffee"
    }

    # result + image
    if prediction[0] in crop_dict:
        crop = crop_dict[prediction[0]]
        result = f"{crop} is the best crop to be cultivated right there"
        image = crop.lower() + ".jpg"
    else:
        result = "Sorry, we could not determine the best crop"
        image = "default.jpg"

    return render_template('result.html', prediction=result, image=image)


# run app
if __name__ == "__main__":
    app.run(debug=True)