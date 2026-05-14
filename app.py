from flask import Flask, request, redirect, render_template, url_for
from flask import session
import psycopg2
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "fallback-secret")
# Database connection
conn = psycopg2.connect(
    dbname="HappyJourney",
    user="postgres",
    password="root",
    host="localhost",
    port="5432"
)
cur = conn.cursor()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/loginPage')
def loginPage():
    message = request.args.get("message") or "Please enter your crendentials to login"
    return render_template("loginPage.html",message=message)

@app.route('/forgotPass')
def forgotPass():
    return render_template("forgotPass.html")

@app.route('/selectRole')
def selectRole():
    return render_template("selectRole.html")

@app.route('/travellerRegistration')
def travellerRegistration():
    return render_template("travellerRegistration.html")

@app.route('/driverRegistration')
def driverRegistration():
    return render_template("driverRegistration.html",step=1)

@app.route('/hotelRegistration')
def hotelRegistration():
    return render_template("hotelRegistration.html",step=1)

@app.route('/manager_home')
def manager_home():
    return render_template("manager_home.html",user_name=session.get('user_name'))


@app.route('/driver_home')
def driver_home():
    return render_template("driver_home.html",user_name=session.get('user_name'))

@app.route('/give_feedback/<trip_id>', methods=['POST'])
def give_feedback(trip_id):


    
    try:
        t_id = session.get('user_id')
        fb_desc = request.form.get('feedback')   # get feedback text from form

        cur = conn.cursor()
        cur.execute(
            "INSERT INTO feedback (t_id, trip_id, fb_desc) VALUES (%s, %s, %s);",
            (t_id, trip_id, fb_desc)
        )
        conn.commit()
        cur.close()

        return redirect(url_for('traveller_home'))

    except Exception as e:
        conn.rollback()
        return redirect(url_for('traveller_home'))


@app.route('/delete_trip/<trip_id>', methods=['GET'])
def delete_trip(trip_id):
    try:
        t_id = session.get('user_id')
        cur = conn.cursor()

        # First delete from itinerary (if it references trip_id and t_id)
        cur.execute(
            "DELETE FROM itinerary WHERE trip_id=%s AND t_id=%s;",
            (trip_id, t_id)
        )

        # Then delete from trip_details
        cur.execute(
            "DELETE FROM trip_details WHERE trip_id=%s AND t_id=%s;",
            (trip_id, t_id)
        )

        conn.commit()
        return redirect(url_for('traveller_home'))

    except Exception as e:
        conn.rollback()
        return redirect(url_for('traveller_home'))

@app.route('/traveller_home')
def traveller_home():
    t_id=session.get('user_id')
    # Fetch the file path from itinerary table
    cur.execute(
            "SELECT trip_id,trip_nm,trip_src,trip_dest,trip_dept_date,trip_arr_date FROM trip_details WHERE t_id=%s;",
            (t_id,)
    )
    data = cur.fetchall()
    return render_template("traveller_home.html",data=data,user_name=session.get('user_name'))

@app.route('/forgot_password', methods=["POST"])
def forgot_password():
    role = request.form.get("role")
    email = request.form.get("email")
    new_pwd = request.form.get("new_pwd")

    try:
        if role == "traveller":
            cur.execute(
                "UPDATE traveller SET t_pass=%s WHERE t_email=%s",
                (new_pwd, email)
            )
            conn.commit()
            return redirect(url_for('loginPage', message="Password updated successfully for traveller!"))

        elif role == "driver":
            cur.execute(
                "UPDATE Driver SET d_pass=%s WHERE d_email=%s",
                (new_pwd, email)
            )
            conn.commit()
            return redirect(url_for('loginPage', message="Password updated successfully for driver!"))

        elif role == "hotel_manager":
            cur.execute(
                "UPDATE Hotel_Manager SET h_pass=%s WHERE h_email=%s",
                (new_pwd, email)
            )
            conn.commit()
            return redirect(url_for('loginPage', message="Password updated successfully for hotel manager!"))

        else:
            return redirect(url_for('loginPage', message="Invalid role or Email!"))

    except Exception as e:
        conn.rollback()
        return f"Error: {str(e)}", 500


@app.route('/login_verfication', methods=["POST"])
def login_verfication():
    role = request.form.get("role")
    email = request.form.get("login_email")
    pwd = request.form.get("login_pwd")

    try:
        if role == "traveller":
            cur.execute("SELECT t_id, t_nm FROM traveller WHERE t_email=%s AND t_pass=%s", (email, pwd))
            user = cur.fetchone()
            if user:
                session['user_id'] = user[0]
                session['role'] = 'traveller'
                session['user_name'] = user[1]
                return redirect(url_for('traveller_home'))
            else:
                return redirect(url_for('loginPage', message="Invalid traveller credentials"))

        elif role == "driver":
            cur.execute("SELECT d_id, d_nm FROM Driver WHERE d_email=%s AND d_pass=%s", (email, pwd))
            user = cur.fetchone()
            if user:
                session['user_id'] = user[0]
                session['role'] = 'driver'
                session['user_name'] = user[1]
                return redirect(url_for('driver_home'))
            else:
                return redirect(url_for('loginPage', message="Invalid driver credentials"))

        elif role == "hotel_manager":
            cur.execute("SELECT h_id, m_nm FROM Hotel_Manager WHERE h_email=%s AND h_pass=%s", (email, pwd))
            user = cur.fetchone()
            if user:
                session['user_id'] = user[0]
                session['role'] = 'hotel_manager'
                session['user_name'] = user[1]
                return redirect(url_for('manager_home'))
            else:
                return redirect(url_for('loginPage', message="Invalid hotel manager credentials"))

        else:
            return redirect(url_for('loginPage', message="Please Register Yourself to Login!"))

    except Exception as e:
        return f"Error: {str(e)}", 500


 #Register traveller 
@app.route("/reg_trvlr", methods=["POST"])
def reg_trvlr():
    # Traveller data
    t_nm = request.form.get("t_nm")
    t_email = request.form.get("t_email")
    t_phone = request.form.get("t_phone")
    t_pass = request.form.get("t_pass")
    t_img = request.files["t_img"].read() if "t_img" in request.files and request.files["t_img"].filename else None

    # Address data
    t_street_nm = request.form.get("t_street_nm")
    t_building = request.form.get("t_building")
    t_district = request.form.get("district")
    t_city = request.form.get("city")
    t_state = request.form.get("state")
    t_pincode = request.form.get("t_pincode")

    try:
            # Insert into Traveller
        print("DEBUG:", t_nm, t_email, t_phone, t_pass)
        cur.execute(
                """
                INSERT INTO traveller 
                (t_nm, t_email, t_phone, t_pass, t_img, t_street_nm, t_building, t_district, t_city, t_state, t_pincode)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (t_nm, t_email, t_phone, t_pass, psycopg2.Binary(t_img) if t_img else None,
                t_street_nm, t_building, t_district, t_city, t_state, t_pincode)
            )
        conn.commit()
    except Exception as e:
        conn.rollback()
        return f"Error: {str(e)}", 500
    
    if 'submit' in request.form:
        return redirect(url_for('loginPage', message="Successfully registered! You can Login"))
    elif 'cancel' in request.form:
        return redirect(url_for('index'))
    else:
        return redirect(url_for('reg_trvlr'))


#Register Hotels
@app.route("/reg_hotel_mgr", methods=["POST"])
def reg_hotel_mgr():
    try:
        # STEP 1: Hotel Manager + Hotel details
        if request.form.get("m_nm"):  # means step 1 form was submitted
            m_nm = request.form.get("m_nm")
            h_email = request.form.get("h_email")
            h_phone = request.form.get("h_phone")
            h_pass = request.form.get("h_pass")
            h_building = request.form.get("h_building")
            h_street = request.form.get("h_street")
            h_district = request.form.get("district")
            h_city = request.form.get("city")
            h_state = request.form.get("state")
            h_pincode = request.form.get("h_pincode")
            h_img = request.files["h_img"].read() if "h_img" in request.files and request.files["h_img"].filename else None

            # Insert into Hotel_Manager and get hotel id
            cur.execute(
                """
                INSERT INTO Hotel_Manager
                (m_nm, h_email, h_phone, h_pass, h_nm, h_street_nm, h_district, h_city, h_state, h_pincode, h_img)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING h_id
                """,
                (m_nm, h_email, h_phone, h_pass, h_building, h_street, h_district, h_city, h_state, h_pincode,
                 psycopg2.Binary(h_img) if h_img else None)
            )
            h_id = cur.fetchone()[0]
            conn.commit()

            # Render step 2 form with hotel id
            return render_template("hotelRegistration.html", step=2, h_id=h_id)

        # STEP 2: Room description
        elif request.form.get("cnt_std") or request.form.get("cnt_del") or request.form.get("cnt_sui"):
            h_id = request.form.get("h_id")  # hidden field in step 2 form

            cnt_std = request.form.get("cnt_std") or 0
            std_price = request.form.get("std_price")

            cnt_del = request.form.get("cnt_del") or 0
            del_price = request.form.get("del_price")

            cnt_sui = request.form.get("cnt_sui") or 0
            sui_price = request.form.get("sui_price")

        # Insert into Room_description
        cur.execute(
            "INSERT INTO Room_description (h_id, cnt_std, cnt_del, cnt_sui) VALUES (%s, %s, %s, %s)",
            (h_id, cnt_std, cnt_del, cnt_sui)
        )

        # Insert into Standard, Deluxe, Suite tables if provided
        if cnt_std and std_price:
            cur.execute("""
                INSERT INTO Standard (h_id, std_price)
                VALUES (%s, %s)
            """, (h_id, std_price))

        if cnt_del and del_price:
            cur.execute("""
                INSERT INTO Deluxe (h_id, del_price)
                VALUES (%s, %s)
            """, (h_id, del_price))

        if cnt_sui and sui_price:
            cur.execute("""
                INSERT INTO Suite (h_id, sui_price)
                VALUES (%s, %s)
            """, (h_id, sui_price))

            conn.commit()
            return redirect(url_for('loginPage', message="Hotel registered successfully! You can Login"))
        elif 'cancel' in request.form:
            return redirect(url_for('index'))
        else:
            return redirect(url_for('hotelRegistration'))

    except Exception as e:
        conn.rollback()
        return f"Error: {str(e)}", 500


#Register Driver
@app.route("/reg_drv", methods=["POST"])
def reg_drv():
    try:
        # STEP 1: Driver personal + address details
        if request.form.get("d_nm"):  # means step 1 form was submitted
            d_nm = request.form.get("d_nm")
            v_number = request.form.get("v_number")
            d_email = request.form.get("d_email")
            d_phone = request.form.get("d_phone")
            d_pass = request.form.get("d_pass")
            d_building = request.form.get("d_building")
            d_street_nm = request.form.get("d_street_nm")
            d_district = request.form.get("district")
            d_city = request.form.get("city")
            d_state = request.form.get("state")
            d_pincode = request.form.get("d_pincode")
            d_img = request.files["d_img"].read() if "d_img" in request.files and request.files["d_img"].filename else None

            # Insert into Driver and get driver id
            cur.execute(
                """
                INSERT INTO Driver
                (d_nm,v_number, d_email, d_pass, d_phone, d_img, d_street_nm, d_building, d_state, d_city, d_district, d_pincode)
                VALUES (%s,%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING d_id
                """,
                (d_nm, v_number, d_email, d_pass, d_phone,
                 psycopg2.Binary(d_img) if d_img else None,
                 d_street_nm, d_building, d_state, d_city, d_district, d_pincode)
            )
            d_id = cur.fetchone()[0]
            conn.commit()

            # Render step 2 form with driver id
            return render_template("driverRegistration.html", step=2, d_id=d_id)

        # STEP 2: Vehicle details
        elif request.form.get("v_type"):
            d_id = request.form.get("d_id")  # hidden field in step 2 form

            
            v_type = request.form.get("v_type")
            v_model_name = request.form.get("v_model_name")
            v_color = request.form.get("v_color")
            mileage = request.form.get("mileage")
            v_capacity = request.form.get("v_capacity")
            fuel_type = request.form.get("fuel_type")

            # Insert into Vehicle linked to driver
            cur.execute(
                """
                INSERT INTO Vehicle
                (v_type, v_model_name, v_color, mileage, v_capacity, fuel_type, d_id)
                VALUES ( %s, %s, %s, %s, %s, %s, %s)
                """,
                ( v_type, v_model_name, v_color, mileage, v_capacity, fuel_type, d_id)
            )
            conn.commit()

            return redirect(url_for('loginPage', message="Driver registered successfully! You can Login"))
        elif 'cancel' in request.form:
            return redirect(url_for('index'))
        else:
            return redirect(url_for('driverRegistration'))

    except Exception as e:
        conn.rollback()
        return f"Error: {str(e)}", 500

@app.route('/new_trip')
def new_trip():
    # Protect route: only logged in users
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Render template with user_name from session
    return render_template('new_trip.html', user_id=session.get('user_id'))

@app.route("/insert_tripDetails", methods=["POST"])
def insert_tripDetails():
    if request.method == "POST":
        # Trip data from form
        trip_nm = request.form.get("trip_nm")
        trip_src = request.form.get("trip_src")   # e.g. "Maharashtra,Pune,Haveli"
        trip_dest = request.form.get("trip_dest") # e.g. "Rajasthan,Udaipur,Palace"
        trip_dept_date = request.form.get("trip_dept_date")
        trip_arr_date = request.form.get("trip_arr_date")
        trip_budget = request.form.get("trip_budget")
        interests = request.form.getlist("interests[]")  # multiple checkboxes

        # Traveller ID comes from session, not form
        t_id = session.get("user_id")
        print("DEBUG t_id:", t_id)

        try:
            # ✅ Convert values into proper Postgres array literals
            trip_src_array = "{" + ",".join(trip_src.split(",")) + "}"
            trip_dest_array = "{" + ",".join(trip_dest.split(",")) + "}"
            interests_array = "{" + ",".join(interests) + "}"

            cur.execute(
                """
                INSERT INTO trip_details
                (t_id, trip_nm, trip_src, trip_dest, trip_dept_date, trip_arr_date, trip_budget, interests)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING trip_id
                """,
                (
                    t_id,
                    trip_nm,
                    trip_src_array,   # ✅ valid text[]
                    trip_dest_array,  # ✅ valid text[]
                    trip_dept_date,
                    trip_arr_date,
                    trip_budget,
                    interests_array   # ✅ valid text[]
                )
            )
            trip_id = cur.fetchone()[0]
            conn.commit()

            # Save trip_id in session
            session["trip_id"] = trip_id

            # ✅ Insert into your second table (example: trip_outputs)
            output_pdf_path = f"static/trip_itineraries/{trip_nm}.txt"  # or however you generate the path
            cur.execute(
                """
                INSERT INTO itinerary (t_id, trip_id, output_pdf_path)
                VALUES (%s, %s, %s)
                """,
                (t_id, trip_id, output_pdf_path)
            )
            # Redirect to display route
            return redirect(url_for("display_trip", trip_id=trip_id,t_id=t_id))

        except Exception as e:
            conn.rollback()
            return f"Error: {str(e)}", 500

import psycopg2.extras
@app.route("/display_trip/<trip_id>/<t_id>", methods=["GET"])
def display_trip(trip_id, t_id):
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Fetch trip details
        cur.execute("SELECT * FROM trip_details WHERE trip_id=%s;", (trip_id,))
        data = cur.fetchone()

        # Fetch the file path from itinerary table
        cur.execute(
            "SELECT output_pdf_path FROM itinerary WHERE trip_id=%s AND t_id=%s;",
            (trip_id, t_id)
        )
        row = cur.fetchone()
        itinerary = None

        if row and row["output_pdf_path"]:
            file_path = row["output_pdf_path"]

            # Open the file and read its contents
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    itinerary = f.read()
            except Exception as file_err:
                itinerary = f"Could not read file: {file_err}"

        conn.commit()

        # Pass both trip data and file contents to template
        return render_template("new_trip.html", data=data, itinerary=itinerary)

    except Exception as e:
        conn.rollback()
        return f"Error: {str(e)}", 500

@app.route('/view_trip/<trip_id>')
def view_trip(trip_id):
    try:
        t_id = session.get('user_id')
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        # Fetch trip details for the logged-in user
        cur.execute("SELECT * FROM trip_details WHERE trip_id=%s AND t_id=%s;", (trip_id, t_id))
        data = cur.fetchone()

        if not data:
            conn.rollback()
            return "Trip not found or access denied", 404

        # Fetch the file path from itinerary table
        cur.execute(
            "SELECT output_pdf_path FROM itinerary WHERE trip_id=%s AND t_id=%s;",
            (trip_id, t_id)
        )
        row = cur.fetchone()
        itinerary = None

        if row and row["output_pdf_path"]:
            file_path = row["output_pdf_path"]

            # Read plain text itinerary file
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    itinerary = f.read()
            except Exception as file_err:
                itinerary = f"Could not read file: {file_err}"

        conn.commit()
        cur.close()

        # Pass both trip data and file contents to template
        return render_template("view_trip.html", data=data, itinerary=itinerary)

    except Exception as e:
        conn.rollback()
        return f"Error: {str(e)}", 500
  
@app.route('/logout')
def logout():
    # Clear session and redirect to index
    session.clear()
    return redirect(url_for('index'))
if __name__ == "__main__":
    app.run(debug=True)
