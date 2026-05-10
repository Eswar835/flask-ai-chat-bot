from flask import Flask, request, jsonify, session, render_template, redirect
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import random
import smtplib
import requests
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# =========================================================
# APP CONFIG
# =========================================================

app = Flask(__name__, template_folder="templates")

# Use environment variables in real projects
app.secret_key = os.getenv("FLASK_SECRET_KEY", "CHANGE_THIS_TO_RANDOM_SECRET_KEY")

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///users.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

print("SERVER STARTING...")

# =========================================================
# DATABASE
# =========================================================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(300), nullable=False)

with app.app_context():
    db.create_all()

# =========================================================
# EMAIL CONFIG
# =========================================================

SENDER_EMAIL = os.getenv("ek5098179@gmail.com", "")
APP_PASSWORD = os.getenv("dbbmngarahumjjec", "")

def send_otp(email, otp):
    try:
        if not SENDER_EMAIL or not APP_PASSWORD:
            print("EMAIL ERROR: Missing SENDER_EMAIL or APP_PASSWORD")
            return False

        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = email
        msg["Subject"] = "OTP Verification"
        msg.attach(MIMEText(f"Your OTP is: {otp}", "plain"))

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.sendmail(SENDER_EMAIL, email, msg.as_string())
        server.quit()

        return True
    except Exception as e:
        print("EMAIL ERROR:", e)
        return False

# =========================================================
# PAGES
# =========================================================

@app.route("/")
def home():
    if "user" not in session:
        return redirect("/login")
    return render_template("index.html")


@app.route("/login")
def login_page():
    return render_template("login.html")


@app.route("/signup")
def signup_page():
    return render_template("signup.html")


@app.route("/forgot-password")
def forgot_password():
    return render_template("forgot_password.html")

# =========================================================
# SIGNUP OTP
# =========================================================

@app.route("/api/send-otp", methods=["POST"])
def send_signup_otp():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip()

    if not email:
        return jsonify({"success": False, "message": "Email is required"})

    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "User exists"})

    otp = str(random.randint(100000, 999999))

    session["signup_email"] = email
    session["signup_otp"] = otp
    session["signup_verified"] = False

    if not send_otp(email, otp):
        return jsonify({"success": False, "message": "Failed to send OTP"})

    return jsonify({"success": True, "message": "OTP sent"})


@app.route("/api/verify-otp", methods=["POST"])
def verify_signup_otp():
    data = request.get_json() or {}
    otp = (data.get("otp") or "").strip()

    if otp == session.get("signup_otp"):
        session["signup_verified"] = True
        return jsonify({"success": True, "message": "OTP verified"})

    return jsonify({"success": False, "message": "Invalid OTP"})


@app.route("/api/register", methods=["POST"])
def register():
    if not session.get("signup_verified"):
        return jsonify({"success": False, "message": "Verify OTP first"})

    data = request.get_json() or {}
    password = data.get("password") or ""
    email = session.get("signup_email")

    if not email:
        return jsonify({"success": False, "message": "Session expired. Start signup again."})

    if not password:
        return jsonify({"success": False, "message": "Password is required"})

    if User.query.filter_by(email=email).first():
        return jsonify({"success": False, "message": "User already exists"})

    user = User(email=email, password=generate_password_hash(password))
    db.session.add(user)
    db.session.commit()

    session.pop("signup_email", None)
    session.pop("signup_otp", None)
    session.pop("signup_verified", None)

    return jsonify({"success": True, "message": "Registered"})

# =========================================================
# LOGIN
# =========================================================

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()

    if user and check_password_hash(user.password, password):
        session["user"] = email
        return jsonify({"success": True, "message": "Login successful"})

    return jsonify({"success": False, "message": "Invalid login"})

# =========================================================
# RESET PASSWORD OTP
# =========================================================

@app.route("/api/send-reset-otp", methods=["POST"])
def send_reset_otp():
    data = request.get_json() or {}
    email = (data.get("email") or "").strip()

    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({"success": False, "message": "User not found"})

    otp = str(random.randint(100000, 999999))

    session["reset_email"] = email
    session["reset_otp"] = otp
    session["reset_verified"] = False

    if not send_otp(email, otp):
        return jsonify({"success": False, "message": "Failed to send OTP"})

    return jsonify({"success": True, "message": "OTP sent"})


@app.route("/api/verify-reset-otp", methods=["POST"])
def verify_reset():
    data = request.get_json() or {}
    otp = (data.get("otp") or "").strip()

    if otp == session.get("reset_otp"):
        session["reset_verified"] = True
        return jsonify({"success": True, "message": "OTP verified"})

    return jsonify({"success": False, "message": "Invalid OTP"})


@app.route("/api/reset-password", methods=["POST"])
def reset_password():
    if not session.get("reset_verified"):
        return jsonify({"success": False, "message": "Verify reset OTP first"})

    data = request.get_json() or {}
    new_password = data.get("password") or ""

    if not new_password:
        return jsonify({"success": False, "message": "Password is required"})

    email = session.get("reset_email")
    user = User.query.filter_by(email=email).first()

    if not user:
        return jsonify({"success": False, "message": "User not found"})

    user.password = generate_password_hash(new_password)
    db.session.commit()

    session.pop("reset_email", None)
    session.pop("reset_otp", None)
    session.pop("reset_verified", None)

    return jsonify({"success": True, "message": "Password updated"})

# =========================================================
@app.route("/history")
def history():
    return render_template("history.html")
# =========================================================

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json() or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"success": False, "reply": "Please type a message"})

    reply = local_bot_reply(message)
    return jsonify({"success": True, "reply": reply})

@app.route("/profile")
def profile():
    return render_template("profile.html")
def local_bot_reply(message):
    msg = message.lower()

    if "hi" in msg or "hello" in msg or "hey" in msg or "how are you" in msg or "hlo" in msg:
        return "Hello! How can I help you?"
    elif "name" in msg:
        return "I am your chatbot."

    # =========================
    # TOP 100 INDIAN FOOD ITEMS
    # =========================

    elif "biryani" in msg:
        return """
🍴 Biryani Recipe

How to Make:
1. Cook rice separately.
2. Prepare masala with onions, tomatoes, spices.
3. Add chicken/vegetables.
4. Layer rice and masala.
5. Cook on low flame.

🎥 YouTube:
https://www.youtube.com/results?search_query=biryani+recipe
"""

    elif "butter chicken" in msg:
        return """
🍴 Butter Chicken Recipe

How to Make:
1. Fry chicken pieces.
2. Prepare tomato butter gravy.
3. Add cream and spices.
4. Mix chicken into gravy.
5. Serve hot with naan.

🎥 YouTube:
https://www.youtube.com/results?search_query=butter+chicken+recipe
"""

    elif "masala dosa" in msg or "dosa" in msg:
        return """
🍴 Masala Dosa Recipe

How to Make:
1. Prepare dosa batter.
2. Spread batter on hot tawa.
3. Add potato masala.
4. Roast until crispy.
5. Serve with chutney.

🎥 YouTube:
https://www.youtube.com/results?search_query=masala+dosa+recipe
"""

    elif "idli" in msg:
        return """
🍴 Idli Recipe

How to Make:
1. Prepare idli batter.
2. Pour batter into idli moulds.
3. Steam for 10 minutes.
4. Serve with sambar.

🎥 YouTube:
https://www.youtube.com/results?search_query=idli+recipe
"""

    elif "vada" in msg:
        return """
🍴 Vada Recipe

How to Make:
1. Prepare urad dal batter.
2. Shape into vadas.
3. Deep fry until golden.
4. Serve hot.

🎥 YouTube:
https://www.youtube.com/results?search_query=vada+recipe
"""

    elif "sambar" in msg:
        return """
🍴 Sambar Recipe

How to Make:
1. Cook dal.
2. Add vegetables and tamarind.
3. Add sambar powder.
4. Boil well and serve.

🎥 YouTube:
https://www.youtube.com/results?search_query=sambar+recipe
"""

    elif "paneer butter masala" in msg:
        return """
🍴 Paneer Butter Masala Recipe

How to Make:
1. Fry paneer cubes.
2. Prepare tomato gravy.
3. Add butter and cream.
4. Add paneer and cook.

🎥 YouTube:
https://www.youtube.com/results?search_query=paneer+butter+masala+recipe
"""

    elif "palak paneer" in msg:
        return """
🍴 Palak Paneer Recipe

How to Make:
1. Boil spinach and grind.
2. Fry paneer cubes.
3. Prepare spinach gravy.
4. Add paneer and cook.

🎥 YouTube:
https://www.youtube.com/results?search_query=palak+paneer+recipe
"""

    elif "chole bhature" in msg:
        return """
🍴 Chole Bhature Recipe

How to Make:
1. Cook chole with spices.
2. Prepare bhature dough.
3. Deep fry bhature.
4. Serve together.

🎥 YouTube:
https://www.youtube.com/results?search_query=chole+bhature+recipe
"""

    elif "rajma chawal" in msg:
        return """
🍴 Rajma Chawal Recipe

How to Make:
1. Cook rajma beans.
2. Prepare onion tomato gravy.
3. Mix rajma with gravy.
4. Serve with rice.

🎥 YouTube:
https://www.youtube.com/results?search_query=rajma+chawal+recipe
"""

    elif "dal makhani" in msg:
        return """
🍴 Dal Makhani Recipe

How to Make:
1. Cook black dal.
2. Add butter and cream.
3. Add spices and simmer.
4. Serve hot.

🎥 YouTube:
https://www.youtube.com/results?search_query=dal+makhani+recipe
"""

    elif "tandoori chicken" in msg:
        return """
🍴 Tandoori Chicken Recipe

How to Make:
1. Marinate chicken with curd and spices.
2. Keep for 2 hours.
3. Grill or bake chicken.
4. Serve hot.

🎥 YouTube:
https://www.youtube.com/results?search_query=tandoori+chicken+recipe
"""

    elif "chicken curry" in msg:
        return """
🍴 Chicken Curry Recipe

How to Make:
1. Fry onions and spices.
2. Add chicken pieces.
3. Add tomato gravy.
4. Cook until soft.

🎥 YouTube:
https://www.youtube.com/results?search_query=chicken+curry+recipe
"""

    elif "fish curry" in msg:
        return """
🍴 Fish Curry Recipe

How to Make:
1. Fry onions and spices.
2. Add tomato and tamarind.
3. Add fish pieces.
4. Cook gently and serve.

🎥 YouTube:
https://www.youtube.com/results?search_query=fish+curry+recipe
"""

    elif "pulao" in msg:
        return """
🍴 Pulao Recipe

How to Make:
1. Fry vegetables and spices.
2. Add rice and water.
3. Cook until rice is soft.
4. Serve hot.

🎥 YouTube:
https://www.youtube.com/results?search_query=pulao+recipe
"""

    elif "fried rice" in msg:
        return """
🍴 Fried Rice Recipe

How to Make:
1. Cook rice separately.
2. Fry vegetables in oil.
3. Add sauces and rice.
4. Mix well and serve.

🎥 YouTube:
https://www.youtube.com/results?search_query=fried+rice+recipe
"""

    elif "paratha" in msg:
        return """
🍴 Paratha Recipe

How to Make:
1. Prepare wheat dough.
2. Roll into circles.
3. Roast on tawa with oil.
4. Serve hot.

🎥 YouTube:
https://www.youtube.com/results?search_query=paratha+recipe
"""

    elif "pani puri" in msg:
        return """
🍴 Pani Puri Recipe

How to Make:
1. Prepare spicy pani.
2. Fill puris with potato mix.
3. Add pani and serve.

🎥 YouTube:
https://www.youtube.com/results?search_query=pani+puri+recipe
"""

    elif "pizza" in msg:
        return """
🍴 Pizza Recipe

How to Make:
1. Spread sauce on pizza base.
2. Add vegetables and cheese.
3. Bake for 15 minutes.
4. Serve hot.

🎥 YouTube:
https://www.youtube.com/results?search_query=pizza+recipe
"""

    elif "burger" in msg:
        return """
🍴 Burger Recipe

How to Make:
1. Cook burger patty.
2. Toast buns.
3. Add vegetables and sauces.
4. Assemble burger and serve.

🎥 YouTube:
https://www.youtube.com/results?search_query=burger+recipe
"""

    elif "gulab jamun" in msg:
        return """
🍴 Gulab Jamun Recipe

How to Make:
1. Prepare dough with milk powder.
2. Make small balls.
3. Deep fry until brown.
4. Soak in sugar syrup.

🎥 YouTube:
https://www.youtube.com/results?search_query=gulab+jamun+recipe
"""

    # =========================
    # REMAINING FOOD ITEMS
    # =========================

    elif any(food in msg for food in [
        "poha","upma","naan","kulcha","samosa","pakora","kachori",
        "bhel puri","dahi puri","momos","spring rolls","chilli chicken",
        "manchurian","hakka noodles","appam","puttu","rasam","pongal",
        "pulihora","korma","kofta curry","bhindi masala","aloo gobi",
        "dum aloo","khichdi","dhokla","jalebi","rasgulla","rasmalai",
        "kheer","halwa","laddu","barfi","kulfi","falooda","lassi",
        "chai","filter coffee","brownie","cookies","shawarma","maggi"
    ]):

        food_name = msg.title()

        return f"""
🍴 {food_name} Recipe

How to Make:
1. Prepare ingredients.
2. Add spices and cook properly.
3. Cook until soft and tasty.
4. Serve hot and fresh.

🎥 YouTube:
https://www.youtube.com/results?search_query={msg.replace(' ', '+')}+recipe
"""

    else:
        return """
Sorry, recipe not found.

Try asking:
- biryani
- dosa
- pizza
- burger
- gulab jamun
- pani puri
"""
    

# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)