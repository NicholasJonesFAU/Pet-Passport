CREATE DATABASE pet_passport;
USE pet_passport;

CREATE TABLE users (
    user_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    phone VARCHAR(25),
    role VARCHAR(50) NOT NULL DEFAULT 'user',
    city VARCHAR(100),
    state VARCHAR(50),
    date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    date_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE households (
    household_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    household_name VARCHAR(150),
    created_by_user_id BIGINT NOT NULL,
    date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by_user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE assets (
    asset_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    uploaded_by_user_id BIGINT,
    storage_key VARCHAR(500) NOT NULL,
    filename VARCHAR(255),
    type VARCHAR(100),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (uploaded_by_user_id)
        REFERENCES users(user_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE household_members (
    household_member_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    household_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    role VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL,
    invited_date TIMESTAMP NULL,
    joined_date TIMESTAMP NULL,
    UNIQUE (household_id, user_id),
    FOREIGN KEY (household_id)
        REFERENCES households(household_id)
        ON DELETE CASCADE,
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE pets (
    pet_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    household_id BIGINT NOT NULL,
    name VARCHAR(100) NOT NULL,
    species VARCHAR(50),
    breed VARCHAR(100),
    birth_date DATE,
    sex VARCHAR(20),
    weight_value DECIMAL(8,2),
    weight_unit VARCHAR(20),
    microchip_id VARCHAR(100),
    photo_asset_id BIGINT,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (household_id)
        REFERENCES households(household_id)
        ON DELETE CASCADE,
    FOREIGN KEY (photo_asset_id)
        REFERENCES assets(asset_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE documents (
    document_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT NOT NULL,
    document_type VARCHAR(100),
    title VARCHAR(255),
    issued_date DATE,
    expiration_date DATE,
    asset_id BIGINT NOT NULL,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (asset_id)
        REFERENCES assets(asset_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE vaccine_types (
    vaccine_type_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    species VARCHAR(50),
    vaccine_duration INT
) ENGINE=InnoDB;

CREATE TABLE pet_vaccinations (
    pet_vaccination_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT NOT NULL,
    vaccine_type_id BIGINT NOT NULL,
    administered_on DATE NOT NULL,
    expiration_date DATE,
    provider_name VARCHAR(255),
    proof_document_id BIGINT,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (vaccine_type_id)
        REFERENCES vaccine_types(vaccine_type_id),
    FOREIGN KEY (proof_document_id)
        REFERENCES documents(document_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE license_types (
    license_type_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    jurisdiction VARCHAR(150)
) ENGINE=InnoDB;

CREATE TABLE pet_licenses (
    pet_license_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT NOT NULL,
    license_type_id BIGINT NOT NULL,
    license_number VARCHAR(100),
    issued_date DATE,
    expiration_date DATE,
    proof_document_id BIGINT,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (license_type_id)
        REFERENCES license_types(license_type_id),
    FOREIGN KEY (proof_document_id)
        REFERENCES documents(document_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE veterinarians (
    vet_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    vet_name VARCHAR(255) NOT NULL,
    clinic_name VARCHAR(255),
    phone VARCHAR(25),
    email VARCHAR(255),
    address VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(50),
    postal_code VARCHAR(20)
) ENGINE=InnoDB;

CREATE TABLE pet_primary_vet (
    pet_primary_vet_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT UNIQUE,
    vet_id BIGINT NOT NULL,
    first_appointment_date DATE,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (vet_id)
        REFERENCES veterinarians(vet_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE appointments (
    appointment_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT NOT NULL,
    vet_id BIGINT NOT NULL,
    appointment_datetime DATETIME NOT NULL,
    reason VARCHAR(255),
    status VARCHAR(50),
    notes TEXT,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (vet_id)
        REFERENCES veterinarians(vet_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE prescriptions (
    prescription_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT NOT NULL,
    vet_id BIGINT NOT NULL,
    medication_name VARCHAR(255) NOT NULL,
    dosage VARCHAR(100),
    directions TEXT,
    start_date DATE,
    end_date DATE,
    status VARCHAR(50),
    proof_document_id BIGINT,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (vet_id)
        REFERENCES veterinarians(vet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (proof_document_id)
        REFERENCES documents(document_id)
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE products (
    product_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    product_type VARCHAR(100) NOT NULL,
    brand VARCHAR(100),
    name VARCHAR(255) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE pet_product_preferences (
    pet_product_preference_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    preference_type VARCHAR(100),
    preference_level DECIMAL(5,2),
    rank_order INT,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (product_id)
        REFERENCES products(product_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE subscriptions (
    subscription_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    household_id BIGINT NOT NULL,
    due_date DATE,
    date_first_subscribed DATE,
    FOREIGN KEY (household_id)
        REFERENCES households(household_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE reminders (
    reminder_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    household_id BIGINT NOT NULL,
    pet_id BIGINT,
    reminder_type VARCHAR(100) NOT NULL,
    title VARCHAR(255) NOT NULL,
    send_date DATETIME NOT NULL,
    status VARCHAR(50) NOT NULL,
    FOREIGN KEY (household_id)
        REFERENCES households(household_id)
        ON DELETE CASCADE,
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE pet_friend_finder_profiles (
    pet_friend_finder_profile_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    pet_id BIGINT UNIQUE,
    opted_in BOOLEAN NOT NULL,
    city VARCHAR(100),
    state VARCHAR(50),
    postal_code VARCHAR(20),
    FOREIGN KEY (pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE friend_finder_requests (
    friend_request_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    from_pet_id BIGINT NOT NULL,
    to_pet_id BIGINT NOT NULL,
    status VARCHAR(50) NOT NULL,
    FOREIGN KEY (from_pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE,
    FOREIGN KEY (to_pet_id)
        REFERENCES pets(pet_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_city ON users(city);
CREATE INDEX idx_households_created_by_user_id ON households(created_by_user_id);
CREATE INDEX idx_pets_household_id ON pets(household_id);
CREATE INDEX idx_pet_vaccinations_pet_id ON pet_vaccinations(pet_id);
CREATE INDEX idx_appointments_pet_id ON appointments(pet_id);
CREATE INDEX idx_prescriptions_pet_id ON prescriptions(pet_id);
CREATE INDEX idx_ppp_pet_id ON pet_product_preferences(pet_id);
CREATE INDEX idx_ppp_product_id ON pet_product_preferences(product_id);

-- Admin info
INSERT INTO users (email, password, first_name, last_name, role, is_active)
VALUES ('nick@email.com', 'admin123', 'Nick', 'Admin', 'admin', TRUE);

INSERT INTO veterinarians
(vet_name, clinic_name, phone, email, address, city, state, postal_code)
VALUES
('Dr. Taylor', 'Happy Tails Veterinary', '555-555-1212', 'frontdesk@happytailsvet.com',
 '123 Pet Lane', 'Boca Raton', 'FL', '33431');

INSERT INTO vaccine_types (name, species, vaccine_duration) VALUES
('Rabies', 'Dog', 365),
('Rabies', 'Cat', 365),
('Distemper', 'Dog', 365),
('Bordetella', 'Dog', 180),
('Feline Leukemia', 'Cat', 365);


USE pet_passport;

ALTER TABLE pets
    ADD COLUMN favorite_food VARCHAR(255) NULL,
    ADD COLUMN favorite_treat VARCHAR(255) NULL;
    


USE pet_passport;

INSERT INTO vaccine_types (name, species, vaccine_duration)
SELECT 'Rabies', 'Dog/Cat', 365 FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM vaccine_types WHERE name = 'Rabies'
);

INSERT INTO vaccine_types (name, species, vaccine_duration)
SELECT 'Distemper', 'Dog', 365 FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM vaccine_types WHERE name = 'Distemper'
);

INSERT INTO vaccine_types (name, species, vaccine_duration)
SELECT 'Bordetella', 'Dog', 180 FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM vaccine_types WHERE name = 'Bordetella'
);

INSERT INTO vaccine_types (name, species, vaccine_duration)
SELECT 'Feline Leukemia', 'Cat', 365 FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM vaccine_types WHERE name = 'Feline Leukemia'
);

INSERT INTO license_types (name, jurisdiction)
SELECT 'County Pet License', 'Palm Beach County' FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM license_types WHERE name = 'County Pet License' AND jurisdiction = 'Palm Beach County'
);

INSERT INTO license_types (name, jurisdiction)
SELECT 'City Pet License', 'Boca Raton' FROM DUAL
WHERE NOT EXISTS (
    SELECT 1 FROM license_types WHERE name = 'City Pet License' AND jurisdiction = 'Boca Raton'
);

INSERT INTO veterinarians (vet_name, clinic_name, phone, email, address, city, state, postal_code)
SELECT 'Dr. Melissa Grant', 'Boca Pet Wellness', '561-555-1010', 'info@bocapetwellness.com', '101 Wellness Way', 'Boca Raton', 'FL', '33431' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM veterinarians WHERE vet_name = 'Dr. Melissa Grant' AND clinic_name = 'Boca Pet Wellness');

INSERT INTO veterinarians (vet_name, clinic_name, phone, email, address, city, state, postal_code)
SELECT 'Dr. Andre Lewis', 'Coral Companion Care', '561-555-2020', 'hello@coralcompanion.com', '202 Companion Ave', 'Delray Beach', 'FL', '33444' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM veterinarians WHERE vet_name = 'Dr. Andre Lewis' AND clinic_name = 'Coral Companion Care');

INSERT INTO veterinarians (vet_name, clinic_name, phone, email, address, city, state, postal_code)
SELECT 'Dr. Priya Shah', 'Sunrise Animal Clinic', '954-555-3030', 'team@sunriseanimalclinic.com', '303 Sunrise Blvd', 'Fort Lauderdale', 'FL', '33301' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM veterinarians WHERE vet_name = 'Dr. Priya Shah' AND clinic_name = 'Sunrise Animal Clinic');

INSERT INTO users (email, password, first_name, last_name, phone, role, city, state, is_active)
SELECT 'alex.demo@email.com', 'demo123', 'Alex', 'Morgan', '561-555-4101', 'user', 'Boca Raton', 'FL', TRUE FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'alex.demo@email.com');

INSERT INTO users (email, password, first_name, last_name, phone, role, city, state, is_active)
SELECT 'jamie.demo@email.com', 'demo123', 'Jamie', 'Patel', '561-555-4102', 'user', 'Delray Beach', 'FL', TRUE FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'jamie.demo@email.com');

INSERT INTO users (email, password, first_name, last_name, phone, role, city, state, is_active)
SELECT 'taylor.demo@email.com', 'demo123', 'Taylor', 'Reed', '954-555-4103', 'user', 'Fort Lauderdale', 'FL', TRUE FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = 'taylor.demo@email.com');

INSERT INTO households (household_name, created_by_user_id)
SELECT 'Morgan Household', u.user_id
FROM users u
WHERE u.email = 'alex.demo@email.com'
  AND NOT EXISTS (SELECT 1 FROM households h WHERE h.household_name = 'Morgan Household');

INSERT INTO households (household_name, created_by_user_id)
SELECT 'Patel Household', u.user_id
FROM users u
WHERE u.email = 'jamie.demo@email.com'
  AND NOT EXISTS (SELECT 1 FROM households h WHERE h.household_name = 'Patel Household');

INSERT INTO households (household_name, created_by_user_id)
SELECT 'Reed Household', u.user_id
FROM users u
WHERE u.email = 'taylor.demo@email.com'
  AND NOT EXISTS (SELECT 1 FROM households h WHERE h.household_name = 'Reed Household');

INSERT INTO household_members (household_id, user_id, role, status, invited_date, joined_date)
SELECT h.household_id, u.user_id, 'Owner', 'Active', NOW(), NOW()
FROM households h
JOIN users u ON
    (h.household_name = 'Morgan Household' AND u.email = 'alex.demo@email.com')
 OR (h.household_name = 'Patel Household' AND u.email = 'jamie.demo@email.com')
 OR (h.household_name = 'Reed Household' AND u.email = 'taylor.demo@email.com')
WHERE NOT EXISTS (
    SELECT 1 FROM household_members hm
    WHERE hm.household_id = h.household_id AND hm.user_id = u.user_id
);

INSERT INTO pets
(household_id, name, species, breed, birth_date, sex, weight_value, weight_unit, microchip_id, favorite_food, favorite_treat, photo_url)
SELECT h.household_id, 'Luna', 'Cat', 'Domestic Shorthair', '2020-04-12', 'Female', 9.5, 'lbs', 'MC-LUNA-001', 'Chicken pate', 'Salmon bites', 'https://placehold.co/600x600?text=Luna'
FROM households h
WHERE h.household_name = 'Morgan Household'
  AND NOT EXISTS (SELECT 1 FROM pets p WHERE p.name = 'Luna' AND p.household_id = h.household_id);

INSERT INTO pets
(household_id, name, species, breed, birth_date, sex, weight_value, weight_unit, microchip_id, favorite_food, favorite_treat, photo_url)
SELECT h.household_id, 'Buddy', 'Dog', 'Golden Retriever', '2019-09-03', 'Male', 62.0, 'lbs', 'MC-BUDDY-002', 'Beef kibble', 'Peanut butter biscuits', 'https://placehold.co/600x600?text=Buddy'
FROM households h
WHERE h.household_name = 'Patel Household'
  AND NOT EXISTS (SELECT 1 FROM pets p WHERE p.name = 'Buddy' AND p.household_id = h.household_id);

INSERT INTO pets
(household_id, name, species, breed, birth_date, sex, weight_value, weight_unit, microchip_id, favorite_food, favorite_treat, photo_url)
SELECT h.household_id, 'Mochi', 'Dog', 'Shiba Inu', '2021-01-18', 'Female', 24.0, 'lbs', 'MC-MOCHI-003', 'Turkey stew', 'Sweet potato chews', 'https://placehold.co/600x600?text=Mochi'
FROM households h
WHERE h.household_name = 'Reed Household'
  AND NOT EXISTS (SELECT 1 FROM pets p WHERE p.name = 'Mochi' AND p.household_id = h.household_id);

INSERT INTO pets
(household_id, name, species, breed, birth_date, sex, weight_value, weight_unit, microchip_id, favorite_food, favorite_treat, photo_url)
SELECT h.household_id, 'Olive', 'Cat', 'Maine Coon', '2018-07-22', 'Female', 12.4, 'lbs', 'MC-OLIVE-004', 'Duck recipe', 'Crunchy tuna treats', 'https://placehold.co/600x600?text=Olive'
FROM households h
WHERE h.household_name = 'Patel Household'
  AND NOT EXISTS (SELECT 1 FROM pets p WHERE p.name = 'Olive' AND p.household_id = h.household_id);

INSERT INTO pet_primary_vet (pet_id, vet_id, first_appointment_date)
SELECT p.pet_id, v.vet_id, '2023-02-01'
FROM pets p
JOIN veterinarians v ON v.clinic_name = 'Boca Pet Wellness'
WHERE p.name = 'Luna'
  AND NOT EXISTS (SELECT 1 FROM pet_primary_vet ppv WHERE ppv.pet_id = p.pet_id);

INSERT INTO pet_primary_vet (pet_id, vet_id, first_appointment_date)
SELECT p.pet_id, v.vet_id, '2022-08-15'
FROM pets p
JOIN veterinarians v ON v.clinic_name = 'Coral Companion Care'
WHERE p.name = 'Buddy'
  AND NOT EXISTS (SELECT 1 FROM pet_primary_vet ppv WHERE ppv.pet_id = p.pet_id);

INSERT INTO pet_primary_vet (pet_id, vet_id, first_appointment_date)
SELECT p.pet_id, v.vet_id, '2024-01-10'
FROM pets p
JOIN veterinarians v ON v.clinic_name = 'Sunrise Animal Clinic'
WHERE p.name = 'Mochi'
  AND NOT EXISTS (SELECT 1 FROM pet_primary_vet ppv WHERE ppv.pet_id = p.pet_id);

INSERT INTO pet_primary_vet (pet_id, vet_id, first_appointment_date)
SELECT p.pet_id, v.vet_id, '2023-05-18'
FROM pets p
JOIN veterinarians v ON v.clinic_name = 'Boca Pet Wellness'
WHERE p.name = 'Olive'
  AND NOT EXISTS (SELECT 1 FROM pet_primary_vet ppv WHERE ppv.pet_id = p.pet_id);

INSERT INTO appointments (pet_id, vet_id, appointment_datetime, reason, status, notes)
SELECT p.pet_id, v.vet_id, DATE_ADD(NOW(), INTERVAL 10 DAY), 'Annual wellness exam', 'Scheduled', 'Demo upcoming appointment'
FROM pets p
JOIN pet_primary_vet ppv ON p.pet_id = ppv.pet_id
JOIN veterinarians v ON ppv.vet_id = v.vet_id
WHERE p.name = 'Luna'
  AND NOT EXISTS (SELECT 1 FROM appointments a WHERE a.pet_id = p.pet_id AND a.reason = 'Annual wellness exam');

INSERT INTO appointments (pet_id, vet_id, appointment_datetime, reason, status, notes)
SELECT p.pet_id, v.vet_id, DATE_ADD(NOW(), INTERVAL 22 DAY), 'Dental cleaning consult', 'Scheduled', 'Demo upcoming appointment'
FROM pets p
JOIN pet_primary_vet ppv ON p.pet_id = ppv.pet_id
JOIN veterinarians v ON ppv.vet_id = v.vet_id
WHERE p.name = 'Buddy'
  AND NOT EXISTS (SELECT 1 FROM appointments a WHERE a.pet_id = p.pet_id AND a.reason = 'Dental cleaning consult');

INSERT INTO pet_vaccinations (pet_id, vaccine_type_id, administered_on, expiration_date, provider_name, proof_document_id)
SELECT p.pet_id, vt.vaccine_type_id, DATE_SUB(CURDATE(), INTERVAL 320 DAY), DATE_ADD(CURDATE(), INTERVAL 30 DAY), 'Boca Pet Wellness', NULL
FROM pets p
JOIN vaccine_types vt ON vt.name = 'Rabies'
WHERE p.name = 'Luna'
  AND NOT EXISTS (SELECT 1 FROM pet_vaccinations pv WHERE pv.pet_id = p.pet_id AND pv.vaccine_type_id = vt.vaccine_type_id);

INSERT INTO pet_vaccinations (pet_id, vaccine_type_id, administered_on, expiration_date, provider_name, proof_document_id)
SELECT p.pet_id, vt.vaccine_type_id, DATE_SUB(CURDATE(), INTERVAL 330 DAY), DATE_ADD(CURDATE(), INTERVAL 20 DAY), 'Coral Companion Care', NULL
FROM pets p
JOIN vaccine_types vt ON vt.name = 'Distemper'
WHERE p.name = 'Buddy'
  AND NOT EXISTS (SELECT 1 FROM pet_vaccinations pv WHERE pv.pet_id = p.pet_id AND pv.vaccine_type_id = vt.vaccine_type_id);

INSERT INTO pet_vaccinations (pet_id, vaccine_type_id, administered_on, expiration_date, provider_name, proof_document_id)
SELECT p.pet_id, vt.vaccine_type_id, DATE_SUB(CURDATE(), INTERVAL 150 DAY), DATE_ADD(CURDATE(), INTERVAL 25 DAY), 'Sunrise Animal Clinic', NULL
FROM pets p
JOIN vaccine_types vt ON vt.name = 'Bordetella'
WHERE p.name = 'Mochi'
  AND NOT EXISTS (SELECT 1 FROM pet_vaccinations pv WHERE pv.pet_id = p.pet_id AND pv.vaccine_type_id = vt.vaccine_type_id);

INSERT INTO pet_vaccinations (pet_id, vaccine_type_id, administered_on, expiration_date, provider_name, proof_document_id)
SELECT p.pet_id, vt.vaccine_type_id, DATE_SUB(CURDATE(), INTERVAL 310 DAY), DATE_ADD(CURDATE(), INTERVAL 45 DAY), 'Boca Pet Wellness', NULL
FROM pets p
JOIN vaccine_types vt ON vt.name = 'Feline Leukemia'
WHERE p.name = 'Olive'
  AND NOT EXISTS (SELECT 1 FROM pet_vaccinations pv WHERE pv.pet_id = p.pet_id AND pv.vaccine_type_id = vt.vaccine_type_id);

INSERT INTO pet_licenses (pet_id, license_type_id, license_number, issued_date, expiration_date, proof_document_id)
SELECT p.pet_id, lt.license_type_id, 'PB-LUNA-2025', DATE_SUB(CURDATE(), INTERVAL 300 DAY), DATE_ADD(CURDATE(), INTERVAL 65 DAY), NULL
FROM pets p
JOIN license_types lt ON lt.name = 'County Pet License'
WHERE p.name = 'Luna'
  AND NOT EXISTS (SELECT 1 FROM pet_licenses pl WHERE pl.pet_id = p.pet_id AND pl.license_number = 'PB-LUNA-2025');

INSERT INTO pet_licenses (pet_id, license_type_id, license_number, issued_date, expiration_date, proof_document_id)
SELECT p.pet_id, lt.license_type_id, 'BR-BUDDY-2025', DATE_SUB(CURDATE(), INTERVAL 280 DAY), DATE_ADD(CURDATE(), INTERVAL 90 DAY), NULL
FROM pets p
JOIN license_types lt ON lt.name = 'City Pet License'
WHERE p.name = 'Buddy'
  AND NOT EXISTS (SELECT 1 FROM pet_licenses pl WHERE pl.pet_id = p.pet_id AND pl.license_number = 'BR-BUDDY-2025');

INSERT INTO prescriptions (pet_id, vet_id, medication_name, dosage, directions, start_date, end_date, status, proof_document_id)
SELECT p.pet_id, v.vet_id, 'Prednisolone', '5 mg', 'Give one tablet daily with food', DATE_SUB(CURDATE(), INTERVAL 15 DAY), DATE_ADD(CURDATE(), INTERVAL 15 DAY), 'Active', NULL
FROM pets p
JOIN pet_primary_vet ppv ON p.pet_id = ppv.pet_id
JOIN veterinarians v ON ppv.vet_id = v.vet_id
WHERE p.name = 'Luna'
  AND NOT EXISTS (SELECT 1 FROM prescriptions pr WHERE pr.pet_id = p.pet_id AND pr.medication_name = 'Prednisolone');

INSERT INTO prescriptions (pet_id, vet_id, medication_name, dosage, directions, start_date, end_date, status, proof_document_id)
SELECT p.pet_id, v.vet_id, 'Heartworm Preventative', '1 chew', 'Give once monthly', DATE_SUB(CURDATE(), INTERVAL 10 DAY), DATE_ADD(CURDATE(), INTERVAL 355 DAY), 'Active', NULL
FROM pets p
JOIN pet_primary_vet ppv ON p.pet_id = ppv.pet_id
JOIN veterinarians v ON ppv.vet_id = v.vet_id
WHERE p.name = 'Buddy'
  AND NOT EXISTS (SELECT 1 FROM prescriptions pr WHERE pr.pet_id = p.pet_id AND pr.medication_name = 'Heartworm Preventative');

INSERT INTO products (product_type, brand, name)
SELECT 'Food', 'Purina Pro Plan', 'Sensitive Skin & Stomach Formula' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM products WHERE brand = 'Purina Pro Plan' AND name = 'Sensitive Skin & Stomach Formula');

INSERT INTO products (product_type, brand, name)
SELECT 'Treat', 'Greenies', 'Dental Treats' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM products WHERE brand = 'Greenies' AND name = 'Dental Treats');

INSERT INTO products (product_type, brand, name)
SELECT 'Food', 'Royal Canin', 'Indoor Adult Cat Food' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM products WHERE brand = 'Royal Canin' AND name = 'Indoor Adult Cat Food');

INSERT INTO products (product_type, brand, name)
SELECT 'Treat', 'Blue Buffalo', 'Bits Soft-Moist Training Treats' FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM products WHERE brand = 'Blue Buffalo' AND name = 'Bits Soft-Moist Training Treats');

INSERT INTO pet_product_preferences (pet_id, product_id, preference_type, preference_level, rank_order)
SELECT p.pet_id, pr.product_id, 'Favorite', 4.8, 1
FROM pets p
JOIN products pr ON pr.brand = 'Purina Pro Plan' AND pr.name = 'Sensitive Skin & Stomach Formula'
WHERE p.name = 'Buddy'
  AND NOT EXISTS (SELECT 1 FROM pet_product_preferences ppp WHERE ppp.pet_id = p.pet_id AND ppp.product_id = pr.product_id);

INSERT INTO pet_product_preferences (pet_id, product_id, preference_type, preference_level, rank_order)
SELECT p.pet_id, pr.product_id, 'Favorite', 4.9, 1
FROM pets p
JOIN products pr ON pr.brand = 'Royal Canin' AND pr.name = 'Indoor Adult Cat Food'
WHERE p.name = 'Luna'
  AND NOT EXISTS (SELECT 1 FROM pet_product_preferences ppp WHERE ppp.pet_id = p.pet_id AND ppp.product_id = pr.product_id);

INSERT INTO pet_product_preferences (pet_id, product_id, preference_type, preference_level, rank_order)
SELECT p.pet_id, pr.product_id, 'Favorite', 4.7, 2
FROM pets p
JOIN products pr ON pr.brand = 'Greenies' AND pr.name = 'Dental Treats'
WHERE p.name = 'Buddy'
  AND NOT EXISTS (SELECT 1 FROM pet_product_preferences ppp WHERE ppp.pet_id = p.pet_id AND ppp.product_id = pr.product_id);

INSERT INTO pet_product_preferences (pet_id, product_id, preference_type, preference_level, rank_order)
SELECT p.pet_id, pr.product_id, 'Favorite', 4.6, 1
FROM pets p
JOIN products pr ON pr.brand = 'Blue Buffalo' AND pr.name = 'Bits Soft-Moist Training Treats'
WHERE p.name = 'Mochi'
  AND NOT EXISTS (SELECT 1 FROM pet_product_preferences ppp WHERE ppp.pet_id = p.pet_id AND ppp.product_id = pr.product_id);

INSERT INTO pet_product_preferences (pet_id, product_id, preference_type, preference_level, rank_order)
SELECT p.pet_id, pr.product_id, 'Favorite', 4.5, 2
FROM pets p
JOIN products pr ON pr.brand = 'Royal Canin' AND pr.name = 'Indoor Adult Cat Food'
WHERE p.name = 'Olive'
  AND NOT EXISTS (SELECT 1 FROM pet_product_preferences ppp WHERE ppp.pet_id = p.pet_id AND ppp.product_id = pr.product_id);