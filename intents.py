from typing import Optional

from models import IntentResult, SQLHint


SCHEMA_GUIDE = """
Data Schema (SQL Server DDL)

CREATE TABLE Customers (
  CustomerId INT IDENTITY PRIMARY KEY,
  CustomerCode VARCHAR(50) UNIQUE NOT NULL,
  CustomerName NVARCHAR(200) NOT NULL,
  Email NVARCHAR(200) NULL,
  Phone NVARCHAR(50) NULL,
  BillingAddress1 NVARCHAR(200) NULL,
  BillingCity NVARCHAR(100) NULL,
  BillingCountry NVARCHAR(100) NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  IsActive BIT NOT NULL DEFAULT 1
);

CREATE TABLE Vendors (
  VendorId INT IDENTITY PRIMARY KEY,
  VendorCode VARCHAR(50) UNIQUE NOT NULL,
  VendorName NVARCHAR(200) NOT NULL,
  Email NVARCHAR(200) NULL,
  Phone NVARCHAR(50) NULL,
  AddressLine1 NVARCHAR(200) NULL,
  City NVARCHAR(100) NULL,
  Country NVARCHAR(100) NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  IsActive BIT NOT NULL DEFAULT 1
);

CREATE TABLE Sites (
  SiteId INT IDENTITY PRIMARY KEY,
  SiteCode VARCHAR(50) UNIQUE NOT NULL,
  SiteName NVARCHAR(200) NOT NULL,
  AddressLine1 NVARCHAR(200) NULL,
  City NVARCHAR(100) NULL,
  Country NVARCHAR(100) NULL,
  TimeZone NVARCHAR(100) NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  IsActive BIT NOT NULL DEFAULT 1
);

CREATE TABLE Locations (
  LocationId INT IDENTITY PRIMARY KEY,
  SiteId INT NOT NULL,
  LocationCode VARCHAR(50) NOT NULL,
  LocationName NVARCHAR(200) NOT NULL,
  ParentLocationId INT NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  IsActive BIT NOT NULL DEFAULT 1,
  CONSTRAINT UQ_Locations_SiteCode UNIQUE (SiteId, LocationCode),
  CONSTRAINT FK_Locations_Site FOREIGN KEY (SiteId) REFERENCES Sites(SiteId),
  CONSTRAINT FK_Locations_Parent FOREIGN KEY (ParentLocationId) REFERENCES Locations(LocationId)
);

CREATE TABLE Items (
  ItemId INT IDENTITY PRIMARY KEY,
  ItemCode NVARCHAR(100) UNIQUE NOT NULL,
  ItemName NVARCHAR(200) NOT NULL,
  Category NVARCHAR(100) NULL,
  UnitOfMeasure NVARCHAR(50) NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  IsActive BIT NOT NULL DEFAULT 1
);

CREATE TABLE Assets (
  AssetId INT IDENTITY PRIMARY KEY,
  AssetTag VARCHAR(100) UNIQUE NOT NULL,
  AssetName NVARCHAR(200) NOT NULL,
  SiteId INT NOT NULL,
  LocationId INT NULL,
  SerialNumber NVARCHAR(200) NULL,
  Category NVARCHAR(100) NULL,
  Status VARCHAR(30) NOT NULL DEFAULT 'Active',
  Cost DECIMAL(18,2) NULL,
  PurchaseDate DATE NULL,
  VendorId INT NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  CONSTRAINT FK_Assets_Site FOREIGN KEY (SiteId) REFERENCES Sites(SiteId),
  CONSTRAINT FK_Assets_Location FOREIGN KEY (LocationId) REFERENCES Locations(LocationId),
  CONSTRAINT FK_Assets_Vendor FOREIGN KEY (VendorId) REFERENCES Vendors(VendorId)
);

CREATE TABLE Bills (
  BillId INT IDENTITY PRIMARY KEY,
  VendorId INT NOT NULL,
  BillNumber VARCHAR(100) NOT NULL,
  BillDate DATE NOT NULL,
  DueDate DATE NULL,
  TotalAmount DECIMAL(18,2) NOT NULL,
  Currency VARCHAR(10) NOT NULL DEFAULT 'USD',
  Status VARCHAR(30) NOT NULL DEFAULT 'Open',
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  CONSTRAINT UQ_Bills_Vendor_BillNumber UNIQUE (VendorId, BillNumber),
  CONSTRAINT FK_Bills_Vendor FOREIGN KEY (VendorId) REFERENCES Vendors(VendorId)
);

CREATE TABLE PurchaseOrders (
  POId INT IDENTITY PRIMARY KEY,
  PONumber VARCHAR(100) NOT NULL,
  VendorId INT NOT NULL,
  PODate DATE NOT NULL,
  Status VARCHAR(30) NOT NULL DEFAULT 'Open',
  SiteId INT NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  CONSTRAINT UQ_PurchaseOrders_Number UNIQUE (PONumber),
  CONSTRAINT FK_PurchaseOrders_Vendor FOREIGN KEY (VendorId) REFERENCES Vendors(VendorId),
  CONSTRAINT FK_PurchaseOrders_Site FOREIGN KEY (SiteId) REFERENCES Sites(SiteId)
);

CREATE TABLE PurchaseOrderLines (
  POLineId INT IDENTITY PRIMARY KEY,
  POId INT NOT NULL,
  LineNumber INT NOT NULL,
  ItemId INT NULL,
  ItemCode NVARCHAR(100) NOT NULL,
  Description NVARCHAR(200) NULL,
  Quantity DECIMAL(18,4) NOT NULL,
  UnitPrice DECIMAL(18,4) NOT NULL,
  CONSTRAINT UQ_PurchaseOrderLines UNIQUE (POId, LineNumber),
  CONSTRAINT FK_PurchaseOrderLines_PO FOREIGN KEY (POId) REFERENCES PurchaseOrders(POId),
  CONSTRAINT FK_PurchaseOrderLines_Item FOREIGN KEY (ItemId) REFERENCES Items(ItemId)
);

CREATE TABLE SalesOrders (
  SOId INT IDENTITY PRIMARY KEY,
  SONumber VARCHAR(100) NOT NULL,
  CustomerId INT NOT NULL,
  SODate DATE NOT NULL,
  Status VARCHAR(30) NOT NULL DEFAULT 'Open',
  SiteId INT NULL,
  CreatedAt DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  UpdatedAt DATETIME2 NULL,
  CONSTRAINT UQ_SalesOrders_Number UNIQUE (SONumber),
  CONSTRAINT FK_SalesOrders_Customer FOREIGN KEY (CustomerId) REFERENCES Customers(CustomerId),
  CONSTRAINT FK_SalesOrders_Site FOREIGN KEY (SiteId) REFERENCES Sites(SiteId)
);

CREATE TABLE SalesOrderLines (
  SOLineId INT IDENTITY PRIMARY KEY,
  SOId INT NOT NULL,
  LineNumber INT NOT NULL,
  ItemId INT NULL,
  ItemCode NVARCHAR(100) NOT NULL,
  Description NVARCHAR(200) NULL,
  Quantity DECIMAL(18,4) NOT NULL,
  UnitPrice DECIMAL(18,4) NOT NULL,
  CONSTRAINT UQ_SalesOrderLines UNIQUE (SOId, LineNumber),
  CONSTRAINT FK_SalesOrderLines_SO FOREIGN KEY (SOId) REFERENCES SalesOrders(SOId),
  CONSTRAINT FK_SalesOrderLines_Item FOREIGN KEY (ItemId) REFERENCES Items(ItemId)
);

CREATE TABLE AssetTransactions (
  AssetTxnId INT IDENTITY PRIMARY KEY,
  AssetId INT NOT NULL,
  FromLocationId INT NULL,
  ToLocationId INT NULL,
  TxnType VARCHAR(30) NOT NULL,
  Quantity INT NOT NULL DEFAULT 1,
  TxnDate DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME(),
  Note NVARCHAR(500) NULL,
  CONSTRAINT FK_AssetTransactions_Asset FOREIGN KEY (AssetId) REFERENCES Assets(AssetId),
  CONSTRAINT FK_AssetTransactions_FromLoc FOREIGN KEY (FromLocationId) REFERENCES Locations(LocationId),
  CONSTRAINT FK_AssetTransactions_ToLoc FOREIGN KEY (ToLocationId) REFERENCES Locations(LocationId)
);

CREATE INDEX IX_Customers_Code ON Customers(CustomerCode);
CREATE INDEX IX_Vendors_Code ON Vendors(VendorCode);
CREATE INDEX IX_Sites_Code ON Sites(SiteCode);
CREATE INDEX IX_Locations_Site_Code ON Locations(SiteId, LocationCode);
CREATE INDEX IX_Assets_Site_Status ON Assets(SiteId, Status);
CREATE INDEX IX_Assets_Location ON Assets(LocationId);
CREATE INDEX IX_Bills_BillDate ON Bills(BillDate);
CREATE INDEX IX_POs_Status_Date ON PurchaseOrders(Status, PODate);
CREATE INDEX IX_SOs_Customer_Date ON SalesOrders(CustomerId, SODate);
CREATE INDEX IX_POL_Item ON PurchaseOrderLines(ItemCode);
CREATE INDEX IX_SOL_Item ON SalesOrderLines(ItemCode);

Use SQL Server dialect.
""".strip()


def detect_intent(user_message: str) -> IntentResult:
    text = user_message.lower()

    def has(*words: str) -> bool:
        return any(w in text for w in words)

    if has("asset", "assets") and has("count", "how many", "total"):
        return IntentResult(
            intent="asset_count",
            hint=SQLHint(
                sql_query=(
                    "SELECT s.SiteName, COUNT(*) AS AssetCount "
                    "FROM Assets a "
                    "JOIN Sites s ON s.SiteId = a.SiteId "
                    "GROUP BY s.SiteName "
                    "ORDER BY AssetCount DESC;"
                ),
                reason="User asked for asset counts.",
            ),
        )

    if has("vendor", "vendors") and has("bill", "bills", "payable"):
        return IntentResult(
            intent="vendor_bills",
            hint=SQLHint(
                sql_query=(
                    "SELECT v.VendorName, COUNT(*) AS BillCount, SUM(b.TotalAmount) AS TotalAmount "
                    "FROM Bills b "
                    "JOIN Vendors v ON v.VendorId = b.VendorId "
                    "GROUP BY v.VendorName "
                    "ORDER BY TotalAmount DESC;"
                ),
                reason="User asked about vendor bills.",
            ),
        )

    if has("purchase order", "po"):
        return IntentResult(
            intent="purchase_orders",
            hint=SQLHint(
                sql_query=(
                    "SELECT TOP 20 PONumber, Status, PODate "
                    "FROM PurchaseOrders "
                    "ORDER BY PODate DESC;"
                ),
                reason="User asked about purchase orders.",
            ),
        )

    if has("sales order", "so", "customer order"):
        return IntentResult(
            intent="sales_orders",
            hint=SQLHint(
                sql_query=(
                    "SELECT TOP 20 SONumber, Status, SODate "
                    "FROM SalesOrders "
                    "ORDER BY SODate DESC;"
                ),
                reason="User asked about sales orders.",
            ),
        )

    return IntentResult(intent="general", hint=None)


def sql_hint_for_message(user_message: str) -> Optional[str]:
    result = detect_intent(user_message)
    if result.hint:
        return result.hint.sql_query
    return None
