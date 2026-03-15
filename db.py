import mysql.connector

DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",          
    "password": "Lilycrazy2016!",      
    "database": "pet_passport"   
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)
