import sqlite3
from pathlib import Path


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIRECTORY = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIRECTORY / "wine_explorer.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def connect_db():
    DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)

    # Enable foreign key enforcement
    connection.execute("PRAGMA foreign_keys = ON")

    # Return rows that can be accessed by column name
    connection.row_factory = sqlite3.Row

    return connection


# --------------------------------------------------
# DATABASE SCHEMA
# --------------------------------------------------

def create_tables(connection):

    connection.executescript("""

        -- ==========================================
        -- 1. USERS
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Users (
            User_ID INTEGER PRIMARY KEY,
            Username TEXT NOT NULL UNIQUE,
            Email TEXT NOT NULL UNIQUE,
            Created_At TEXT NOT NULL
        );


        -- ==========================================
        -- 2. COUNTRIES
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Countries (
            Country_ID INTEGER PRIMARY KEY,
            Country_Name TEXT NOT NULL UNIQUE
        );


        -- ==========================================
        -- 3. REGIONS
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Regions (
            Region_ID INTEGER PRIMARY KEY,
            Region_Name TEXT NOT NULL,
            Country_ID INTEGER NOT NULL,
            Parent_Region_ID INTEGER,
            Region_Type TEXT NOT NULL,

            UNIQUE (Region_ID, Country_ID),

            CHECK (
                Parent_Region_ID IS NULL
                OR Parent_Region_ID != Region_ID
            ),

            FOREIGN KEY (Country_ID)
                REFERENCES Countries(Country_ID),

            FOREIGN KEY (Parent_Region_ID, Country_ID)
                REFERENCES Regions(Region_ID, Country_ID)
        );


        -- ==========================================
        -- 4. PRODUCERS
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Producers (
            Producer_ID INTEGER PRIMARY KEY,
            Producer_Name TEXT NOT NULL,
            Region_ID INTEGER,
            Website TEXT,
            Description TEXT,

            FOREIGN KEY (Region_ID)
                REFERENCES Regions(Region_ID)
        );


        -- ==========================================
        -- 5. WINES
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Wines (
            Wine_ID INTEGER PRIMARY KEY,
            Wine_Name TEXT NOT NULL,
            Vintage INTEGER,
            Producer_ID INTEGER NOT NULL,
            Region_ID INTEGER,
            Alcohol_Percentage REAL,
            Wine_Style TEXT,
            Description TEXT,
            Created_At TEXT NOT NULL,

            CHECK (
                Vintage IS NULL
                OR Vintage BETWEEN 1800 AND 2100
            ),

            CHECK (
                Alcohol_Percentage IS NULL
                OR Alcohol_Percentage BETWEEN 0 AND 100
            ),

            FOREIGN KEY (Producer_ID)
                REFERENCES Producers(Producer_ID),

            FOREIGN KEY (Region_ID)
                REFERENCES Regions(Region_ID)
        );


        -- Prevent duplicate wine records for the same
        -- producer, wine name, and vintage.
        -- COALESCE treats NULL vintage as NV (-1).

        CREATE UNIQUE INDEX IF NOT EXISTS
            idx_unique_wine_vintage
        ON Wines (
            Producer_ID,
            Wine_Name,
            COALESCE(Vintage, -1)
        );


        -- ==========================================
        -- 6. GRAPES
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Grapes (
            Grape_ID INTEGER PRIMARY KEY,
            Grape_Name TEXT NOT NULL UNIQUE,

            Color TEXT NOT NULL
                CHECK (Color IN ('Red', 'White', 'Pink', 'Other')),

            Description TEXT
        );


        -- ==========================================
        -- 7. WINE_GRAPES
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Wine_Grapes (
            Wine_ID INTEGER NOT NULL,
            Grape_ID INTEGER NOT NULL,
            Percentage REAL,

            PRIMARY KEY (Wine_ID, Grape_ID),

            CHECK (
                Percentage IS NULL
                OR Percentage BETWEEN 0 AND 100
            ),

            FOREIGN KEY (Wine_ID)
                REFERENCES Wines(Wine_ID),

            FOREIGN KEY (Grape_ID)
                REFERENCES Grapes(Grape_ID)
        );


        -- ==========================================
        -- 8. TASTINGS
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Tastings (
            Tasting_ID INTEGER PRIMARY KEY,
            Wine_ID INTEGER NOT NULL,
            User_ID INTEGER NOT NULL,
            Tasting_Date TEXT NOT NULL,

            Rating REAL,

            Aroma TEXT,
            Flavor TEXT,
            Acidity TEXT,
            Tannins TEXT,
            Body TEXT,
            Finish TEXT,
            General_Notes TEXT,

            CHECK (
                Rating IS NULL
                OR Rating IN (
                    1, 1.5, 2, 2.5, 3,
                    3.5, 4, 4.5, 5
                )
            ),

            FOREIGN KEY (Wine_ID)
                REFERENCES Wines(Wine_ID),

            FOREIGN KEY (User_ID)
                REFERENCES Users(User_ID)
        );


        -- ==========================================
        -- 9. PURCHASES
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Purchases (
            Purchase_ID INTEGER PRIMARY KEY,
            User_ID INTEGER NOT NULL,
            Wine_ID INTEGER NOT NULL,

            Quantity_Purchased INTEGER NOT NULL,
            Quantity_Remaining INTEGER NOT NULL,

            Purchase_Date TEXT NOT NULL,
            Purchase_Price INTEGER,
            Purchase_Location TEXT,
            Notes TEXT,

            CHECK (Quantity_Purchased >= 1),

            CHECK (
                Quantity_Remaining >= 0
                AND Quantity_Remaining <= Quantity_Purchased
            ),

            CHECK (
                Purchase_Price IS NULL
                OR Purchase_Price >= 0
            ),

            FOREIGN KEY (User_ID)
                REFERENCES Users(User_ID),

            FOREIGN KEY (Wine_ID)
                REFERENCES Wines(Wine_ID)
        );


        -- ==========================================
        -- 10. WISHLIST
        -- ==========================================

        CREATE TABLE IF NOT EXISTS Wishlist (
            Wishlist_ID INTEGER PRIMARY KEY,
            User_ID INTEGER NOT NULL,
            Wine_ID INTEGER NOT NULL,
            Date_Added TEXT NOT NULL,
            Notes TEXT,

            UNIQUE (User_ID, Wine_ID),

            FOREIGN KEY (User_ID)
                REFERENCES Users(User_ID),

            FOREIGN KEY (Wine_ID)
                REFERENCES Wines(Wine_ID)
        );


        -- ==========================================
        -- INDEXES
        -- ==========================================

        CREATE INDEX IF NOT EXISTS idx_regions_country
            ON Regions(Country_ID);

        CREATE INDEX IF NOT EXISTS idx_producers_region
            ON Producers(Region_ID);

        CREATE INDEX IF NOT EXISTS idx_wines_producer
            ON Wines(Producer_ID);

        CREATE INDEX IF NOT EXISTS idx_wines_region
            ON Wines(Region_ID);

        CREATE INDEX IF NOT EXISTS idx_tastings_user
            ON Tastings(User_ID);

        CREATE INDEX IF NOT EXISTS idx_tastings_wine
            ON Tastings(Wine_ID);

        CREATE INDEX IF NOT EXISTS idx_purchases_user
            ON Purchases(User_ID);

        CREATE INDEX IF NOT EXISTS idx_purchases_wine
            ON Purchases(Wine_ID);

        CREATE INDEX IF NOT EXISTS idx_wishlist_user
            ON Wishlist(User_ID);

    """)

    connection.commit()


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_database():
    connection = connect_db()

    try:
        create_tables(connection)
        print("Wine Explorer database initialized successfully!")

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()