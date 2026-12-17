# ZSecurity – Problem Research

## 1. Project Information

Project Name: ZSecurity-Society Vehicle Identity & Security Verification System

Implementation Location:
Arihant Aaradhya Phase 1, Maharashtra, India.

Project Category:
Web Application / Backend Engineering /
Data Engineering.

## 2. Problem Statement

Residential societies have multiple registered
two-wheelers and four-wheelers.

Security personnel need to identify whether a
vehicle entering or parking inside the society
belongs to a registered resident.

Traditional vehicle passes generally use serial
numbers or basic identification details.

Security personnel may need to manually check
vehicle registers or contact residents to verify
vehicle ownership.

This process can make vehicle verification
slower and less organised.

## 3. Proposed Solution

ZSecurity proposes a QR-based vehicle identity
and verification platform.

Each registered vehicle will receive a unique
QR code printed on its vehicle sticker.

Authorised security personnel can scan the QR
code using a mobile phone and retrieve the
relevant vehicle registration information.

## 4. Target Users

Primary User:
Society Security Personnel.

Secondary User:
Society Administrator.

Initial Expected Scale:
- 100–200 registered vehicles.
- 2–4 security personnel.
- One society administrator.

## 5. Proposed Features

- Unique QR code for every vehicle.
- Vehicle registration management.
- Resident and flat information management.
- Secure security personnel login.
- QR-based vehicle verification.
- Vehicle activation and deactivation.
- Scan history and audit logging.
- Data ingestion and validation.
- Vehicle analytics dashboard.

## 6. Technical Approach

Backend: Python + FastAPI

Frontend: React + Vite

Database: MySQL 8.4 LTS

ORM: SQLAlchemy

Migrations: Alembic

Data Engineering:
Python, Pandas, MySQL and SQL-based ETL.

Data Architecture:
Bronze, Silver and Gold layers.

## 7. Initial Research Hypothesis

A QR-based vehicle identification system may
reduce manual verification effort and improve
the efficiency of society security operations.

This hypothesis will be validated through
discussions with actual security personnel.

## 8. Existing Solution Research

To be completed after reviewing existing
society management and vehicle verification
platforms.

## 9. Fieldwork Status

Access to society vehicle registration records:
Available.

Security personnel interview:
3 Things They Said
1. During peak morning or evening hours, looking up vehicle details or typing long codes manually slows down the line when multiple cars wait at the gate.
2. Visitors sometimes arrive with an expired or cancelled pass, or the vehicle number at the gate does not match what was expected.
3. Guards often need a quick way to check whether a scan was allowed or denied and why without digging through separate logs.

Data validation:
Completed — 27 scan entries exported to `data.csv`

## 10. Research Conclusion

ZSecurity aims to provide a centralised,
secure and data-driven vehicle verification
solution for residential societies.

The final system design will be refined based
on actual user feedback and field observations.