# Wine Explorer — Database Design

## 1. Project Overview

Wine Explorer is a wine cataloging, tasting, and analytics application designed to help users track wines they have tasted, purchased, collected, or want to try.

The project is being developed in stages:

1. Relational database design and implementation
2. Python application and analytics
3. AWS deployment and a cloud-hosted application

The initial database uses SQLite to provide a lightweight, local development environment. The schema is designed with relational principles and future migration to a more scalable database system in mind.

## 2. Design Principles

The database follows these core principles:

- **Normalization:** Avoid unnecessary duplication and maintain consistent data.
- **Referential integrity:** Foreign keys ensure relationships reference valid records.
- **Shared catalog, personal activity:** Wine information is shared across users, while tastings, purchases, and wishlists belong to individual users.
- **Optional information:** Unknown or unavailable details should remain NULL rather than requiring placeholder values.
- **Extensibility:** The schema should support future application features without requiring fundamental redesign.
- **Data integrity:** Database constraints enforce important business rules wherever practical.
- **Separation of concerns:** The database stores structured data, while the Python application will handle user interaction, additional validation, and analytics.

## 3. Database Entities

The database currently contains ten tables.

| Table | Purpose |
|---|---|
| Users | Stores user account information |
| Countries | Stores country-level geographic entities |
| Regions | Stores hierarchical geographic areas |
| Producers | Stores wineries and wine producers |
| Wines | Stores individual wine catalog entries |
| Grapes | Stores grape varieties |
| Wine_Grapes | Connects wines to grape varieties |
| Tastings | Stores user-specific tasting experiences |
| Purchases | Stores user-specific wine purchase lots and inventory |
| Wishlist | Stores wines users want to try or acquire |

## 4. Entity Definitions

### 4.1 Users

Stores basic user account information.

| Column | Type | Constraints |
|---|---|---|
| User_ID | INTEGER | Primary Key |
| Username | TEXT | Required, Unique |
| Email | TEXT | Required, Unique |
| Created_At | TEXT | Required |

Each user may have zero or more tasting records, purchase records, and wishlist entries.

Authentication credentials and password management are not currently implemented in the database schema.

### 4.2 Countries

Stores country-level geographic information.

| Column | Type | Constraints |
|---|---|---|
| Country_ID | INTEGER | Primary Key |
| Country_Name | TEXT | Required, Unique |

Countries are modeled separately from Regions to prevent duplicated country information and support consistent geographic relationships.

### 4.3 Regions

Stores geographic areas associated with wine production and origin.

| Column | Type | Constraints |
|---|---|---|
| Region_ID | INTEGER | Primary Key |
| Region_Name | TEXT | Required |
| Country_ID | INTEGER | Required, Foreign Key → Countries |
| Parent_Region_ID | INTEGER | Nullable, Self-referencing Foreign Key |
| Region_Type | TEXT | Required |

Examples of region types include:

- State or Province
- Region
- Subregion
- Appellation
- Other geographic designation

Regions can form a hierarchy. For example, a subregion may reference a larger region as its parent.

A region's parent must belong to the same country. The schema also prevents a region from directly referencing itself as its parent.

The current schema does not prevent longer circular hierarchies, such as Region A → Region B → Region A. This may be addressed through application validation or additional database logic in a future iteration.

### 4.4 Producers

Stores winery and producer information.

| Column | Type | Constraints |
|---|---|---|
| Producer_ID | INTEGER | Primary Key |
| Producer_Name | TEXT | Required |
| Region_ID | INTEGER | Nullable, Foreign Key → Regions |
| Website | TEXT | Nullable |
| Description | TEXT | Nullable |

A producer may exist in the catalog without having any associated wines.

Producer location is distinct from wine origin. A producer's location does not necessarily represent the region where a specific wine was produced.

### 4.5 Wines

Stores individual wine catalog entries.

| Column | Type | Constraints |
|---|---|---|
| Wine_ID | INTEGER | Primary Key |
| Wine_Name | TEXT | Required |
| Vintage | INTEGER | Nullable |
| Producer_ID | INTEGER | Required, Foreign Key → Producers |
| Region_ID | INTEGER | Nullable, Foreign Key → Regions |
| Alcohol_Percentage | REAL | Nullable |
| Wine_Style | TEXT | Nullable |
| Description | TEXT | Nullable |
| Created_At | TEXT | Required |

Each wine must reference exactly one producer.

Vintage is nullable to support non-vintage wines.

The database currently enforces the following rules:

- Vintage must fall between 1800 and 2100 when provided.
- Alcohol_Percentage must be between 0 and 100 when provided.
- A wine cannot be duplicated under the same producer, wine name, and vintage combination.

The wine uniqueness rule treats NULL vintage as a distinct non-vintage designation.

This means wine identity currently depends on the combination of:

**Producer + Wine Name + Vintage**

This approach assumes that a producer does not release two distinct wines with the exact same name and vintage. If the catalog later needs to support such cases, the identity rules may need refinement.

Wine records can exist without any tasting, purchase, grape association, or wishlist entry.

### 4.6 Grapes

Stores grape variety information.

| Column | Type | Constraints |
|---|---|---|
| Grape_ID | INTEGER | Primary Key |
| Grape_Name | TEXT | Required, Unique |
| Color | TEXT | Required |
| Description | TEXT | Nullable |

Color is restricted to the following values:

- Red
- White
- Pink
- Other

Grape varieties are cataloged independently from wines to avoid duplicating grape information across multiple wine records.

### 4.7 Wine_Grapes

Associates wines with grape varieties.

| Column | Type | Constraints |
|---|---|---|
| Wine_ID | INTEGER | Primary Key Component, Foreign Key → Wines |
| Grape_ID | INTEGER | Primary Key Component, Foreign Key → Grapes |
| Percentage | REAL | Nullable |

The composite primary key is:

**(Wine_ID, Grape_ID)**

This prevents the same grape variety from being associated with the same wine more than once.

Percentage represents the grape's proportion in the wine's blend.

Percentage may be NULL when the exact composition is unknown. If provided, it must be between 0 and 100.

The database does not currently enforce that all grape percentages for a wine add up to 100. This may be handled through application validation or additional database logic in a future iteration.

### 4.8 Tastings

Stores user-specific tasting experiences.

| Column | Type | Constraints |
|---|---|---|
| Tasting_ID | INTEGER | Primary Key |
| Wine_ID | INTEGER | Required, Foreign Key → Wines |
| User_ID | INTEGER | Required, Foreign Key → Users |
| Tasting_Date | TEXT | Required |
| Rating | REAL | Nullable |
| Aroma | TEXT | Nullable |
| Flavor | TEXT | Nullable |
| Acidity | TEXT | Nullable |
| Tannins | TEXT | Nullable |
| Body | TEXT | Nullable |
| Finish | TEXT | Nullable |
| General_Notes | TEXT | Nullable |

Each tasting belongs to one user and references one wine.

Users may record multiple tasting experiences for the same wine.

Ratings use a five-star scale in half-star increments:

- 1.0
- 1.5
- 2.0
- 2.5
- 3.0
- 3.5
- 4.0
- 4.5
- 5.0

A tasting may exist without a rating.

Tasting descriptors and notes are optional, allowing users to record only the information they have available.

### 4.9 Purchases

Stores individual wine purchase lots and inventory information.

| Column | Type | Constraints |
|---|---|---|
| Purchase_ID | INTEGER | Primary Key |
| User_ID | INTEGER | Required, Foreign Key → Users |
| Wine_ID | INTEGER | Required, Foreign Key → Wines |
| Quantity_Purchased | INTEGER | Required, Minimum 1 |
| Quantity_Remaining | INTEGER | Required, Minimum 0, Maximum Quantity_Purchased |
| Purchase_Date | TEXT | Required |
| Purchase_Price | INTEGER | Nullable, Minimum 0 |
| Purchase_Location | TEXT | Nullable |
| Notes | TEXT | Nullable |

Each purchase record belongs to one user and references one wine.

Separate purchase records represent separate purchase lots. This allows users to track different acquisition dates, prices, locations, and remaining quantities for the same wine.

Purchase price is stored as integer cents rather than a floating-point value to avoid common monetary precision issues.

For example:

- $25.00 is stored as 2500
- $12.99 is stored as 1299

The current schema tracks remaining inventory through Quantity_Remaining.

It does not yet maintain a separate history of inventory transactions, such as individual bottle consumption, transfers, or adjustments. This could be added in a future iteration if detailed inventory history becomes a requirement.

### 4.10 Wishlist

Stores wines a user wants to try or acquire.

| Column | Type | Constraints |
|---|---|---|
| Wishlist_ID | INTEGER | Primary Key |
| User_ID | INTEGER | Required, Foreign Key → Users |
| Wine_ID | INTEGER | Required, Foreign Key → Wines |
| Date_Added | TEXT | Required |
| Notes | TEXT | Nullable |

A wishlist entry belongs to one user and references one wine.

The database enforces uniqueness on:

**(User_ID, Wine_ID)**

This prevents the same user from adding the same wine to their wishlist more than once.

Different users may independently add the same wine to their wishlists.

## 5. Relationships

The primary relationships are:

| Relationship | Cardinality | Description |
|---|---|---|
| Countries → Regions | One-to-Many | A country can contain multiple regions |
| Regions → Regions | One-to-Many | A region may contain child regions |
| Regions → Producers | One-to-Many | A region may contain multiple producers |
| Producers → Wines | One-to-Many | A producer may create multiple wines |
| Regions → Wines | One-to-Many | A region may be associated with multiple wines |
| Wines ↔ Grapes | Many-to-Many | A wine may contain multiple grape varieties |
| Users → Tastings | One-to-Many | A user may record multiple tastings |
| Wines → Tastings | One-to-Many | A wine may have multiple tasting records |
| Users → Purchases | One-to-Many | A user may record multiple purchase lots |
| Wines → Purchases | One-to-Many | A wine may have multiple purchase lots |
| Users → Wishlist | One-to-Many | A user may have multiple wishlist entries |
| Wines → Wishlist | One-to-Many | A wine may appear in multiple users' wishlists |

The many-to-many relationship between Wines and Grapes is resolved through the Wine_Grapes junction table.

## 6. Shared Catalog and User-Specific Data

The database separates shared wine information from individual user activity.

### Shared catalog

The following tables contain shared catalog information:

- Countries
- Regions
- Producers
- Wines
- Grapes
- Wine_Grapes

These records describe wine-related entities independently of any particular user.

### User-specific information

The following tables contain personal activity:

- Tastings
- Purchases
- Wishlist

Each of these tables references a User_ID so that records can be associated with the correct user.

This structure supports multiple users sharing a common wine catalog while maintaining separate tasting histories, collections, and preferences.

## 7. Data Types and Conventions

### Identifiers

Primary keys use INTEGER identifiers.

Foreign keys reference the corresponding primary keys to maintain relational integrity.

### Dates and timestamps

Dates and timestamps are stored as TEXT using ISO 8601 conventions.

Examples:

- Date: `2026-12-17`
- UTC timestamp: `2026-12-17T20:30:00Z`

The database currently requires date fields to be populated but does not validate their formatting. The Python application will be responsible for validating date and timestamp formats.

### Monetary values

Monetary values are stored as integer cents.

This convention avoids floating-point precision problems when storing and calculating prices.

### Nullable values

NULL represents information that is unknown, unavailable, or not applicable.

Optional fields are not required to contain placeholder values such as "Unknown" or "N/A."

## 8. Integrity and Business Rules

The schema currently enforces the following rules:

- Usernames must be unique.
- Email addresses must be unique.
- Country names must be unique.
- Grape names must be unique.
- Every wine must reference a valid producer.
- A wine's producer, name, and vintage combination must be unique.
- A region must reference a valid country.
- A region's parent, when provided, must belong to the same country.
- A region cannot directly reference itself as its parent.
- Wine vintage must be within the configured range when provided.
- Alcohol percentage must be between 0 and 100 when provided.
- Wine-to-grape relationships cannot be duplicated.
- Grape blend percentages must be between 0 and 100 when provided.
- Tasting ratings must be NULL or a valid half-star rating from 1 to 5.
- Purchase quantity must be at least 1.
- Remaining quantity cannot be negative or exceed purchased quantity.
- Purchase price cannot be negative when provided.
- A user cannot wishlist the same wine more than once.
- Foreign keys must reference valid records.

SQLite foreign-key enforcement is enabled for each database connection through:

`PRAGMA foreign_keys = ON`

## 9. Indexing

Indexes are included on frequently referenced foreign-key columns and other fields used to support common lookups.

Current indexing includes:

- Regions.Country_ID
- Producers.Region_ID
- Wines.Producer_ID
- Wines.Region_ID
- Tastings.User_ID
- Tastings.Wine_ID
- Purchases.User_ID
- Purchases.Wine_ID
- Wishlist.User_ID

A unique index also enforces the wine identity rule based on producer, wine name, and vintage.

Indexes may be added, removed, or adjusted as application query patterns and database size evolve.

## 10. Validation Responsibilities

The database enforces structural integrity and selected business rules through:

- Primary keys
- Foreign keys
- NOT NULL constraints
- UNIQUE constraints
- CHECK constraints
- Indexes

The Python application will provide additional validation, including:

- Date and timestamp format validation
- User input validation
- Website and email format validation
- More detailed wine catalog validation
- Grape blend percentage totals
- Prevention of circular regional hierarchies
- Application-level error handling and user feedback

Some validation may later be moved into database constraints or triggers if it becomes important to enforce those rules independently of the application.

## 11. Current Limitations and Future Enhancements

The current schema is a foundation for the first version of Wine Explorer.

Potential future improvements include:

- User authentication and secure credential management
- Inventory transaction history
- More comprehensive regional hierarchy validation
- Validation of total grape blend percentages
- Additional wine classification and metadata
- Improved catalog deduplication and producer matching
- Data import and export capabilities
- Migration from SQLite to PostgreSQL
- Cloud deployment and multi-user application access

These enhancements should be introduced as requirements emerge rather than adding unnecessary complexity to the initial database.

## 12. Testing and Verification

Database behavior is verified through the test suite located at:

`tests/test_database.py`

The tests cover:

- Table structure
- Primary keys
- Foreign keys
- Required fields
- Unique constraints
- Wine identity and vintage rules
- Tasting rating rules
- Purchase rules
- Wishlist rules
- Wine and grape relationships
- Regional hierarchy constraints
- Optional fields
- Referential integrity
- Database integrity

Run the test suite from the project root:

`python -m tests.test_database`

The tests use temporary records and roll back changes to avoid leaving test data in the development database.

The test suite provides a baseline for database correctness. Additional tests will be added as application features are implemented.