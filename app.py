from flask import Flask, render_template, request, redirect, url_for, session, flash
from db import get_db

app = Flask(__name__)
app.secret_key = "petpassport2024"


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def get_user_household(cursor, user_id):
    cursor.execute(
        """
        SELECT h.household_id, h.household_name
        FROM households h
        JOIN household_members hm ON h.household_id = hm.household_id
        WHERE hm.user_id = %s AND hm.status = 'Active'
        ORDER BY h.household_id
        LIMIT 1
        """,
        (user_id,),
    )
    return cursor.fetchone()


def get_pet_for_user(cursor, pet_id, user_id):
    cursor.execute(
        """
        SELECT p.*
        FROM pets p
        JOIN households h ON p.household_id = h.household_id
        JOIN household_members hm ON h.household_id = hm.household_id
        WHERE p.pet_id = %s AND hm.user_id = %s AND hm.status = 'Active'
        LIMIT 1
        """,
        (pet_id, user_id),
    )
    return cursor.fetchone()


def get_default_vet_id(cursor, pet_id):
    cursor.execute(
        "SELECT vet_id FROM pet_primary_vet WHERE pet_id = %s LIMIT 1",
        (pet_id,),
    )
    row = cursor.fetchone()
    if row:
        return row["vet_id"] if isinstance(row, dict) else row[0]

    cursor.execute("SELECT vet_id FROM veterinarians ORDER BY vet_id LIMIT 1")
    row = cursor.fetchone()
    if not row:
        return None
    return row["vet_id"] if isinstance(row, dict) else row[0]


def build_user_display_name(user):
    first_name = (user.get("first_name") or "").strip()
    last_name = (user.get("last_name") or "").strip()
    full_name = f"{first_name} {last_name}".strip()
    return full_name or user.get("email", "User")


def admin_required():
    """Returns True if admin is logged in, False otherwise."""
    return "admin_id" in session


# ─────────────────────────────────────────────
# HOME
# ─────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ─────────────────────────────────────────────
# USER AUTH
# ─────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        first_name = (request.form.get("first_name") or "").strip()
        last_name = (request.form.get("last_name") or "").strip()
        legacy_name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        if not first_name and legacy_name:
            parts = legacy_name.split(None, 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ""

        if not email or not password:
            flash("Email and password are required.", "error")
            return redirect(url_for("register"))

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        if cursor.fetchone():
            conn.close()
            flash("That email is already registered.", "error")
            return redirect(url_for("register"))

        cursor.execute(
            """
            INSERT INTO users (first_name, last_name, email, password)
            VALUES (%s, %s, %s, %s)
            """,
            (first_name or None, last_name or None, email, password),
        )
        conn.commit()
        user_id = cursor.lastrowid

        household_name = f"{first_name or 'My'}'s Household"
        cursor.execute(
            """
            INSERT INTO households (household_name, created_by_user_id)
            VALUES (%s, %s)
            """,
            (household_name, user_id),
        )
        conn.commit()
        household_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO household_members
            (household_id, user_id, role, status, joined_date)
            VALUES (%s, %s, %s, %s, NOW())
            """,
            (household_id, user_id, "Owner", "Active"),
        )
        conn.commit()
        conn.close()

        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email") or ""
        password = request.form.get("password") or ""

        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT user_id, email, first_name, last_name
            FROM users
            WHERE email = %s AND password = %s AND is_active = TRUE
            """,
            (email, password),
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session["user_id"] = user["user_id"]
            session["user_name"] = build_user_display_name(user)
            return redirect(url_for("dashboard"))

        flash("Wrong email or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ─────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    household = get_user_household(cursor, session["user_id"])

    pets = []
    if household:
        cursor.execute(
            """
            SELECT pet_id, name, species, breed
            FROM pets
            WHERE household_id = %s
            ORDER BY name
            """,
            (household["household_id"],),
        )
        pets = cursor.fetchall()

    conn.close()
    return render_template("dashboard.html", household=household, pets=pets)


# ─────────────────────────────────────────────
# PETS
# ─────────────────────────────────────────────

@app.route("/pets/add", methods=["GET", "POST"])
def add_pet():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    household = get_user_household(cursor, session["user_id"])

    if not household:
        conn.close()
        flash("No household was found for this account.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute(
        """
        SELECT vet_id, vet_name, clinic_name
        FROM veterinarians
        ORDER BY clinic_name, vet_name
        """
    )
    vets = cursor.fetchall()

    if request.method == "POST":
        weight_value = request.form.get("weight_value") or request.form.get("weight_lbs") or None
        weight_unit = request.form.get("weight_unit") or "lbs"

        cursor.execute(
            """
            INSERT INTO pets (
                household_id, name, species, breed, birth_date,
                sex, weight_value, weight_unit, microchip_id,
                favorite_food, favorite_treat
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                household["household_id"],
                request.form["name"],
                request.form.get("species") or None,
                request.form.get("breed") or None,
                request.form.get("birth_date") or None,
                request.form.get("sex") or None,
                weight_value,
                weight_unit,
                request.form.get("microchip_id") or None,
                request.form.get("favorite_food") or None,
                request.form.get("favorite_treat") or None,
            ),
        )
        conn.commit()
        pet_id = cursor.lastrowid

        vet_id = request.form.get("vet_id") or None
        if vet_id:
            cursor.execute(
                """
                INSERT INTO pet_primary_vet (pet_id, vet_id, first_appointment_date)
                VALUES (%s, %s, %s)
                """,
                (pet_id, vet_id, None),
            )
            conn.commit()

        conn.close()
        flash("Pet added!", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))

    conn.close()
    return render_template("pet_form.html", pet=None, vets=vets, primary_vet=None)




@app.route("/vets/new", methods=["GET", "POST"])
def add_vet():
    if "user_id" not in session and not admin_required():
        flash("Please log in first.", "error")
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        vet_name = (request.form.get("vet_name") or "").strip()
        clinic_name = (request.form.get("clinic_name") or "").strip() or None
        phone = (request.form.get("phone") or "").strip() or None
        email = (request.form.get("email") or "").strip() or None
        address = (request.form.get("address") or "").strip() or None
        city = (request.form.get("city") or "").strip() or None
        state = (request.form.get("state") or "").strip() or None
        postal_code = (request.form.get("postal_code") or "").strip() or None

        if not vet_name:
            conn.close()
            flash("Veterinarian name is required.", "error")
            return redirect(url_for("add_vet"))

        cursor.execute(
            """
            INSERT INTO veterinarians
            (vet_name, clinic_name, phone, email, address, city, state, postal_code)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (vet_name, clinic_name, phone, email, address, city, state, postal_code),
        )
        conn.commit()
        conn.close()
        flash("Veterinarian added successfully.", "success")
        return redirect(url_for("add_pet"))

    conn.close()
    return render_template("vet_form.html")


@app.route("/pets/<int:pet_id>")
def pet_detail(pet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    pet = get_pet_for_user(cursor, pet_id, session["user_id"])

    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute(
        """
        SELECT vt.name AS vaccine_name, pv.administered_on, pv.expiration_date,
               pv.provider_name
        FROM pet_vaccinations pv
        JOIN vaccine_types vt ON pv.vaccine_type_id = vt.vaccine_type_id
        WHERE pv.pet_id = %s
        ORDER BY pv.administered_on DESC
        """,
        (pet_id,),
    )
    vaccinations = cursor.fetchall()

    cursor.execute(
        """
        SELECT lt.name AS license_name, lt.jurisdiction, pl.license_number,
               pl.issued_date, pl.expiration_date
        FROM pet_licenses pl
        JOIN license_types lt ON pl.license_type_id = lt.license_type_id
        WHERE pl.pet_id = %s
        ORDER BY pl.expiration_date ASC, pl.pet_license_id DESC
        """,
        (pet_id,),
    )
    licenses = cursor.fetchall()

    cursor.execute(
        """
        SELECT a.appointment_datetime, a.reason, a.status, a.notes,
               v.vet_name, v.clinic_name
        FROM appointments a
        JOIN veterinarians v ON a.vet_id = v.vet_id
        WHERE a.pet_id = %s
        ORDER BY a.appointment_datetime DESC
        """,
        (pet_id,),
    )
    appointments = cursor.fetchall()

    cursor.execute(
        """
        SELECT p.medication_name, p.dosage, p.directions,
               p.start_date, p.end_date, p.status,
               v.vet_name, v.clinic_name
        FROM prescriptions p
        JOIN veterinarians v ON p.vet_id = v.vet_id
        WHERE p.pet_id = %s
        ORDER BY p.start_date DESC, p.prescription_id DESC
        """,
        (pet_id,),
    )
    prescriptions = cursor.fetchall()

    cursor.execute(
        """
        SELECT v.vet_name, v.clinic_name, v.phone, v.email,
               v.address, v.city, v.state, v.postal_code
        FROM pet_primary_vet ppv
        JOIN veterinarians v ON ppv.vet_id = v.vet_id
        WHERE ppv.pet_id = %s
        LIMIT 1
        """,
        (pet_id,),
    )
    vet = cursor.fetchone()

    conn.close()
    return render_template(
        "pet_detail.html",
        pet=pet,
        vaccinations=vaccinations,
        licenses=licenses,
        appointments=appointments,
        prescriptions=prescriptions,
        vet=vet,
    )

@app.route("/pets/<int:pet_id>/edit", methods=["GET", "POST"])
def edit_pet(pet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    pet = get_pet_for_user(cursor, pet_id, session["user_id"])

    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute(
        """
        SELECT vet_id, vet_name, clinic_name
        FROM veterinarians
        ORDER BY clinic_name, vet_name
        """
    )
    vets = cursor.fetchall()

    cursor.execute(
        """
        SELECT v.vet_id, v.vet_name, v.clinic_name
        FROM pet_primary_vet ppv
        JOIN veterinarians v ON ppv.vet_id = v.vet_id
        WHERE ppv.pet_id = %s
        LIMIT 1
        """,
        (pet_id,),
    )
    primary_vet = cursor.fetchone()

    if request.method == "POST":
        weight_value = request.form.get("weight_value") or request.form.get("weight_lbs") or None
        weight_unit = request.form.get("weight_unit") or pet.get("weight_unit") or "lbs"

        cursor.execute(
            """
            UPDATE pets
            SET name = %s,
                species = %s,
                breed = %s,
                birth_date = %s,
                sex = %s,
                weight_value = %s,
                weight_unit = %s,
                microchip_id = %s,
                favorite_food = %s,
                favorite_treat = %s
            WHERE pet_id = %s
            """,
            (
                request.form["name"],
                request.form.get("species") or None,
                request.form.get("breed") or None,
                request.form.get("birth_date") or None,
                request.form.get("sex") or None,
                weight_value,
                weight_unit,
                request.form.get("microchip_id") or None,
                request.form.get("favorite_food") or None,
                request.form.get("favorite_treat") or None,
                pet_id,
            ),
        )

        cursor.execute("DELETE FROM pet_primary_vet WHERE pet_id = %s", (pet_id,))
        vet_id = request.form.get("vet_id") or None
        if vet_id:
            cursor.execute(
                """
                INSERT INTO pet_primary_vet (pet_id, vet_id, first_appointment_date)
                VALUES (%s, %s, %s)
                """,
                (pet_id, vet_id, None),
            )

        conn.commit()
        conn.close()
        flash("Pet updated.", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))

    conn.close()
    return render_template("pet_form.html", pet=pet, vets=vets, primary_vet=primary_vet)



@app.route("/pets/<int:pet_id>/delete", methods=["POST"])
def delete_pet(pet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    pet = get_pet_for_user(cursor, pet_id, session["user_id"])
    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute("DELETE FROM pets WHERE pet_id = %s", (pet_id,))
    conn.commit()
    conn.close()
    flash("Pet removed.", "info")
    return redirect(url_for("dashboard"))


# ─────────────────────────────────────────────
# VACCINATIONS
# ─────────────────────────────────────────────

@app.route("/pets/<int:pet_id>/vaccinations/add", methods=["GET", "POST"])
def add_vaccination(pet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    pet = get_pet_for_user(cursor, pet_id, session["user_id"])

    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute("SELECT vaccine_type_id, name FROM vaccine_types ORDER BY name")
    vaccine_types = cursor.fetchall()

    if request.method == "POST":
        administered_on = request.form.get("administered_on") or request.form.get("date_given")
        if not administered_on:
            conn.close()
            flash("Vaccination date is required.", "error")
            return redirect(url_for("add_vaccination", pet_id=pet_id))

        cursor.execute(
            """
            INSERT INTO pet_vaccinations
            (pet_id, vaccine_type_id, administered_on, expiration_date, provider_name)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                pet_id,
                request.form["vaccine_type_id"],
                administered_on,
                request.form.get("expiration_date") or None,
                request.form.get("provider_name") or None,
            ),
        )
        conn.commit()
        conn.close()
        flash("Vaccination added.", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))

    conn.close()
    return render_template("vaccination_form.html", pet_id=pet_id, vaccine_types=vaccine_types)


# ─────────────────────────────────────────────
# APPOINTMENTS
# ─────────────────────────────────────────────

@app.route("/pets/<int:pet_id>/appointments/add", methods=["GET", "POST"])
def add_appointment(pet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    pet = get_pet_for_user(cursor, pet_id, session["user_id"])
    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute("SELECT vet_id, vet_name, clinic_name FROM veterinarians ORDER BY vet_name")
    vets = cursor.fetchall()

    if request.method == "POST":
        appointment_datetime = request.form.get("appointment_datetime") or request.form.get("appointment_date")
        vet_id = request.form.get("vet_id") or get_default_vet_id(cursor, pet_id)

        if not appointment_datetime:
            conn.close()
            flash("Appointment date/time is required.", "error")
            return redirect(url_for("add_appointment", pet_id=pet_id))

        if not vet_id:
            conn.close()
            flash("Please add at least one veterinarian before scheduling appointments.", "error")
            return redirect(url_for("pet_detail", pet_id=pet_id))

        cursor.execute(
            """
            INSERT INTO appointments (pet_id, vet_id, appointment_datetime, reason, status, notes)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                pet_id,
                vet_id,
                appointment_datetime,
                request.form.get("reason") or None,
                request.form.get("status") or "Scheduled",
                request.form.get("notes") or None,
            ),
        )
        conn.commit()
        conn.close()
        flash("Appointment added.", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))

    conn.close()
    return render_template("appointment_form.html", pet_id=pet_id, vets=vets)


# ─────────────────────────────────────────────
# PRESCRIPTIONS
# ─────────────────────────────────────────────

@app.route("/pets/<int:pet_id>/prescriptions/add", methods=["GET", "POST"])
def add_prescription(pet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    pet = get_pet_for_user(cursor, pet_id, session["user_id"])
    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute("SELECT vet_id, vet_name, clinic_name FROM veterinarians ORDER BY vet_name")
    vets = cursor.fetchall()

    if request.method == "POST":
        vet_id = request.form.get("vet_id") or get_default_vet_id(cursor, pet_id)
        if not vet_id:
            conn.close()
            flash("Please add at least one veterinarian before adding prescriptions.", "error")
            return redirect(url_for("pet_detail", pet_id=pet_id))

        cursor.execute(
            """
            INSERT INTO prescriptions
            (pet_id, vet_id, medication_name, dosage, directions, start_date, end_date, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                pet_id,
                vet_id,
                request.form["medication_name"],
                request.form.get("dosage") or None,
                request.form.get("directions") or request.form.get("frequency") or None,
                request.form.get("start_date") or None,
                request.form.get("end_date") or None,
                request.form.get("status") or "Active",
            ),
        )
        conn.commit()
        conn.close()
        flash("Prescription added.", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))

    conn.close()
    return render_template("prescription_form.html", pet_id=pet_id, vets=vets)


# ─────────────────────────────────────────────
# PET PASSPORT (printable)
# ─────────────────────────────────────────────

@app.route("/pets/<int:pet_id>/passport")
def pet_passport(pet_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    pet = get_pet_for_user(cursor, pet_id, session["user_id"])

    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute(
        """
        SELECT vt.name AS vaccine_name, pv.administered_on, pv.expiration_date, pv.provider_name
        FROM pet_vaccinations pv
        JOIN vaccine_types vt ON pv.vaccine_type_id = vt.vaccine_type_id
        WHERE pv.pet_id = %s
        ORDER BY pv.administered_on DESC
        """,
        (pet_id,),
    )
    vaccinations = cursor.fetchall()

    cursor.execute(
        """
        SELECT p.medication_name, p.dosage, p.directions, p.start_date, p.end_date, p.status,
               v.vet_name, v.clinic_name
        FROM prescriptions p
        JOIN veterinarians v ON p.vet_id = v.vet_id
        WHERE p.pet_id = %s
        ORDER BY p.start_date DESC, p.prescription_id DESC
        """,
        (pet_id,),
    )
    prescriptions = cursor.fetchall()

    cursor.execute(
        """
        SELECT v.vet_name, v.clinic_name, v.phone, v.email,
               v.address, v.city, v.state, v.postal_code
        FROM pet_primary_vet ppv
        JOIN veterinarians v ON ppv.vet_id = v.vet_id
        WHERE ppv.pet_id = %s
        LIMIT 1
        """,
        (pet_id,),
    )
    vet = cursor.fetchone()

    conn.close()
    return render_template(
        "passport.html",
        pet=pet,
        vaccinations=vaccinations,
        prescriptions=prescriptions,
        vet=vet,
    )


# ─────────────────────────────────────────────
# ADMIN AUTH
# ─────────────────────────────────────────────

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    # Already logged in as admin → go to dashboard
    if admin_required():
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        email    = (request.form.get("email") or "").strip()
        password = request.form.get("password") or ""

        conn   = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT user_id, email, first_name, last_name, role
            FROM users
            WHERE email = %s AND password = %s AND role = 'admin'
            """,
            (email, password),
        )
        admin = cursor.fetchone()
        conn.close()

        if admin:
            session["admin_id"]   = admin["user_id"]
            session["admin_name"] = (
                f"{admin.get('first_name') or ''} {admin.get('last_name') or ''}".strip()
                or admin["email"]
            )
            flash("Welcome back!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Invalid admin credentials.", "error")

    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    flash("Logged out of admin.", "info")
    return redirect(url_for("index"))


# ─────────────────────────────────────────────
# ADMIN DASHBOARD
# ─────────────────────────────────────────────

@app.route("/admin")
def admin_dashboard():
    if not admin_required():
        flash("Admin login required.", "error")
        return redirect(url_for("admin_login"))

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    # Total counts
    cursor.execute("SELECT COUNT(*) AS cnt FROM users WHERE role != 'admin'")
    total_users = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) AS cnt FROM pets")
    total_pets = cursor.fetchone()["cnt"]

    cursor.execute("SELECT COUNT(*) AS cnt FROM households")
    total_households = cursor.fetchone()["cnt"]

    # Upcoming appointments in the next 30 days
    cursor.execute(
        """
        SELECT COUNT(*) AS cnt
        FROM appointments
        WHERE appointment_datetime BETWEEN NOW() AND DATE_ADD(NOW(), INTERVAL 30 DAY)
          AND status = 'Scheduled'
        """
    )
    upcoming_appointments = cursor.fetchone()["cnt"]

    # Vaccinations expiring in the next 60 days
    cursor.execute(
        """
        SELECT COUNT(*) AS cnt
        FROM pet_vaccinations
        WHERE expiration_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 60 DAY)
        """
    )
    expiring_vaccinations = cursor.fetchone()["cnt"]

    # 5 most recently registered users
    cursor.execute(
        """
        SELECT user_id, first_name, last_name, email, city, date_created AS created_at
        FROM users
        WHERE role != 'admin'
        ORDER BY date_created DESC
        LIMIT 5
        """
    )
    recent_users = cursor.fetchall()

    conn.close()
    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_pets=total_pets,
        total_households=total_households,
        upcoming_appointments=upcoming_appointments,
        expiring_vaccinations=expiring_vaccinations,
        recent_users=recent_users,
    )


# ─────────────────────────────────────────────
# ADMIN – USER LIST
# ─────────────────────────────────────────────

@app.route("/admin/users")
def admin_users():
    if not admin_required():
        flash("Admin login required.", "error")
        return redirect(url_for("admin_login"))

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    # Users with household count and pet count
    cursor.execute(
        """
        SELECT
            u.user_id,
            u.first_name,
            u.last_name,
            u.email,
            u.city,
            u.role,
            u.date_created AS created_at,
            COUNT(DISTINCT h.household_id) AS household_count,
            COUNT(DISTINCT p.pet_id)       AS pet_count
        FROM users u
        LEFT JOIN household_members hm ON u.user_id = hm.user_id AND hm.status = 'Active'
        LEFT JOIN households h         ON hm.household_id = h.household_id
        LEFT JOIN pets p               ON h.household_id  = p.household_id
        GROUP BY u.user_id, u.first_name, u.last_name, u.email, u.city, u.role, u.date_created
        ORDER BY u.date_created DESC
        """
    )
    users = cursor.fetchall()
    conn.close()

    return render_template("admin_users.html", users=users)


# ─────────────────────────────────────────────
# ADMIN – TOP PRODUCTS BY CITY
# ─────────────────────────────────────────────

@app.route("/admin/top-products")
def admin_top_products():
    if not admin_required():
        flash("Admin login required.", "error")
        return redirect(url_for("admin_login"))

    city_filter = (request.args.get("city") or "").strip()

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    # Distinct cities that have product preference data (for the filter dropdown)
    cursor.execute(
        """
        SELECT DISTINCT u.city
        FROM users u
        JOIN household_members hm ON u.user_id = hm.user_id AND hm.status = 'Active'
        JOIN households h         ON hm.household_id = h.household_id
        JOIN pets pt              ON h.household_id  = pt.household_id
        JOIN pet_product_preferences ppp ON pt.pet_id = ppp.pet_id
        WHERE u.city IS NOT NULL AND u.city != ''
        ORDER BY u.city
        """
    )
    cities = [row["city"] for row in cursor.fetchall()]

    # Top products, optionally filtered by owner city
    if city_filter:
        cursor.execute(
            """
            SELECT
                p.product_id,
                p.name AS product_name,
                p.brand,
                p.product_type,
                COUNT(ppp.pet_id)          AS preference_count,
                ROUND(AVG(ppp.preference_level), 1) AS avg_rating
            FROM products p
            JOIN pet_product_preferences ppp ON p.product_id = ppp.product_id
            JOIN pets pt                     ON ppp.pet_id   = pt.pet_id
            JOIN households h                ON pt.household_id = h.household_id
            JOIN household_members hm        ON h.household_id  = hm.household_id
                                            AND hm.status = 'Active'
            JOIN users u                     ON hm.user_id = u.user_id
            WHERE u.city = %s
            GROUP BY p.product_id, p.name, p.brand, p.product_type
            ORDER BY preference_count DESC, avg_rating DESC
            LIMIT 10
            """,
            (city_filter,),
        )
    else:
        cursor.execute(
            """
            SELECT
                p.product_id,
                p.name AS product_name,
                p.brand,
                p.product_type,
                COUNT(ppp.pet_id)                   AS preference_count,
                ROUND(AVG(ppp.preference_level), 1) AS avg_rating
            FROM products p
            JOIN pet_product_preferences ppp ON p.product_id = ppp.product_id
            GROUP BY p.product_id, p.name, p.brand, p.product_type
            ORDER BY preference_count DESC, avg_rating DESC
            LIMIT 10
            """
        )

    products = cursor.fetchall()
    conn.close()

    return render_template(
        "admin_top_products.html",
        products=products,
        cities=cities,
        city_filter=city_filter,
    )


# ─────────────────────────────────────────────
# ADMIN – VACCINE EXPIRATION REPORT
# ─────────────────────────────────────────────

@app.route("/admin/vaccine-report")
def admin_vaccine_report():
    if not admin_required():
        flash("Admin login required.", "error")
        return redirect(url_for("admin_login"))

    conn   = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            pt.pet_id,
            pt.name                                    AS pet_name,
            pt.species,
            vt.name                                  AS vaccine_name,
            pv.administered_on,
            pv.expiration_date,
            DATEDIFF(pv.expiration_date, CURDATE())    AS days_until_expiry,
            CONCAT(COALESCE(u.first_name,''), ' ',
                   COALESCE(u.last_name,''))           AS owner_name,
            u.email                                    AS owner_email
        FROM pet_vaccinations pv
        JOIN vaccine_types vt ON pv.vaccine_type_id = vt.vaccine_type_id
        JOIN pets pt          ON pv.pet_id = pt.pet_id
        JOIN households h     ON pt.household_id = h.household_id
        JOIN household_members hm ON h.household_id = hm.household_id
                                 AND hm.status = 'Active'
        JOIN users u          ON hm.user_id = u.user_id
        WHERE pv.expiration_date BETWEEN CURDATE()
                                     AND DATE_ADD(CURDATE(), INTERVAL 60 DAY)
        ORDER BY pv.expiration_date ASC
        """
    )
    vaccinations = cursor.fetchall()
    conn.close()

    return render_template("admin_vaccine_report.html", vaccinations=vaccinations)


# Add these routes to your existing app.py
# Place them BELOW: app = Flask(__name__)

@app.route("/pets/<int:pet_id>/licenses/new", methods=["GET", "POST"])
def add_pet_license(pet_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM pets WHERE pet_id = %s", (pet_id,))
    pet = cursor.fetchone()
    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute("SELECT * FROM license_types ORDER BY name")
    license_types = cursor.fetchall()

    if request.method == "POST":
        license_type_id = request.form.get("license_type_id")
        license_number = request.form.get("license_number")
        issued_date = request.form.get("issued_date") or None
        expiration_date = request.form.get("expiration_date") or None

        cursor.execute(
            """
            INSERT INTO pet_licenses
            (pet_id, license_type_id, license_number, issued_date, expiration_date, proof_document_id)
            VALUES (%s, %s, %s, %s, %s, NULL)
            """,
            (pet_id, license_type_id, license_number, issued_date, expiration_date),
        )
        conn.commit()
        conn.close()

        flash("License added successfully.", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))

    conn.close()
    return render_template("license_form.html", pet=pet, license_types=license_types)


@app.route("/pets/<int:pet_id>/vaccinations/new", methods=["GET", "POST"])
def add_pet_vaccination(pet_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM pets WHERE pet_id = %s", (pet_id,))
    pet = cursor.fetchone()
    if not pet:
        conn.close()
        flash("Pet not found.", "error")
        return redirect(url_for("dashboard"))

    cursor.execute("SELECT * FROM vaccine_types ORDER BY name, species")
    vaccine_types = cursor.fetchall()

    if request.method == "POST":
        vaccine_type_id = request.form.get("vaccine_type_id")
        administered_on = request.form.get("administered_on")
        expiration_date = request.form.get("expiration_date") or None
        provider_name = request.form.get("provider_name") or None

        cursor.execute(
            """
            INSERT INTO pet_vaccinations
            (pet_id, vaccine_type_id, administered_on, expiration_date, provider_name, proof_document_id)
            VALUES (%s, %s, %s, %s, %s, NULL)
            """,
            (pet_id, vaccine_type_id, administered_on, expiration_date, provider_name),
        )
        conn.commit()
        conn.close()

        flash("Vaccination added successfully.", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))

    conn.close()
    return render_template("pet_vaccination_form.html", pet=pet, vaccine_types=vaccine_types)


@app.route("/license-types/new", methods=["GET", "POST"])
def add_license_type():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form.get("name")
        jurisdiction = request.form.get("jurisdiction")

        cursor.execute(
            """
            INSERT INTO license_types (name, jurisdiction)
            VALUES (%s, %s)
            """,
            (name, jurisdiction),
        )
        conn.commit()
        conn.close()

        flash("License type added successfully.", "success")
        return redirect(url_for("dashboard"))

    conn.close()
    return render_template("license_type_form.html")


@app.route("/vaccine-types/new", methods=["GET", "POST"])
def add_vaccine_type():
    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form.get("name")
        species = request.form.get("species")
        vaccine_duration = request.form.get("vaccine_duration") or None

        cursor.execute(
            """
            INSERT INTO vaccine_types (name, species, vaccine_duration)
            VALUES (%s, %s, %s)
            """,
            (name, species, vaccine_duration),
        )
        conn.commit()
        conn.close()

        flash("Vaccine type added successfully.", "success")
        return redirect(url_for("dashboard"))

    conn.close()
    return render_template("vaccine_type_form.html")

if __name__ == "__main__":
    app.run(debug=True)
