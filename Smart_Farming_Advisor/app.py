from flask import Flask, request, render_template, redirect, url_for, session
import numpy as np
import pickle
from models import db, User, Prediction

# load model and scalers
model = pickle.load(open('model.pkl', 'rb'))
sc = pickle.load(open('standscaler.pkl', 'rb'))
ms = pickle.load(open('minmaxscaler.pkl', 'rb'))

# create app
app = Flask(__name__)
app.secret_key = 'smart-farming-advisor-secret-key-19483'

# configure database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///crop_advisor.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# initialize db
db.init_app(app)

# auto-create database files and tables if they don't exist
with app.app_context():
    # Self-healing database initialization: if schema is outdated, drop and recreate
    try:
        User.query.with_entities(User.phone_number).first()
    except Exception:
        print("Database schema mismatch detected. Recreating database tables...")
        db.drop_all()
    db.create_all()

import re

def validate_phone(phone):
    phone = phone.strip()
    
    if not phone.isdigit():
        return False, "Phone Number must contain only digits (no spaces, dashes, or letters)."
    
    length = len(phone)
    if length < 10 or length > 15:
        return False, "Phone Number must be between 10 and 15 digits long."
    
    # If exactly 10 digits, validate standard Indian mobile format (starts with 6-9)
    if length == 10:
        if not re.match(r'^[6-9]\d{9}$', phone):
            return False, "10-digit mobile number must start with 6, 7, 8, or 9."
            
    return True, ""

# ================= LOGIN PAGE =================
@app.route('/')
def login_page():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template("login.html")


# ================= HANDLE LOGIN =================
@app.route('/login', methods=['POST'])
def login():
    name = request.form['name']
    phone = request.form['phone']
    city = request.form['city']

    # Validate phone number
    is_valid, error_msg = validate_phone(phone)
    if not is_valid:
        from flask import flash
        flash(error_msg)
        return redirect(url_for('login_page'))

    # find user or create a new one using phone_number
    user = User.query.filter_by(phone_number=phone).first()
    if user:
        # update city/name if changed
        user.name = name
        user.city = city
    else:
        user = User(name=name, phone_number=phone, city=city)
        db.session.add(user)
    
    db.session.commit()

    # set user in session
    session['user_id'] = user.id

    # after login → go to crop page
    return redirect(url_for('index'))


# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_page'))


# ================= CROP INPUT PAGE =================
@app.route('/home')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user = User.query.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login_page'))
        
    return render_template("index.html", user=user)


# ================= PREDICT =================
@app.route("/predict", methods=['POST'])
def predict():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))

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
        crop = "Unknown"
        result = "Sorry, we could not determine the best crop"
        image = "default.jpg"

    # save prediction to database
    new_prediction = Prediction(
        user_id=session['user_id'],
        nitrogen=N,
        phosphorus=P,
        potassium=K,
        temperature=temp,
        humidity=humidity,
        ph=pH,
        rainfall=rainfall,
        predicted_crop=crop
    )
    db.session.add(new_prediction)
    db.session.commit()

    return render_template('result.html', prediction=result, image=image)


# ================= PREDICTION HISTORY =================
@app.route('/history')
def history():
    if 'user_id' not in session:
        return redirect(url_for('login_page'))
    
    user = User.query.get(session['user_id'])
    if not user:
        session.clear()
        return redirect(url_for('login_page'))
        
    predictions = Prediction.query.filter_by(user_id=user.id).order_by(Prediction.prediction_time.desc()).all()
    return render_template('history.html', user=user, predictions=predictions)


# run app
if __name__ == "__main__":
    app.run(debug=True)