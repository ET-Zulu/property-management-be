# Database Setup for Team Members

## 1. Copy environment template
cp .env.example .env

## 2. Edit .env with your credentials
- Change database password to match your PostgreSQL
- Generate a new SECRET_KEY (use: openssl rand -hex 32)
- Set DEBUG=False for production

## 3. Start PostgreSQL (Docker)
docker run -d --name property-auction-db \
  -e POSTGRES_PASSWORD=your_password_here \
  -e POSTGRES_DB=property_auction_db \
  -p 5432:5432 postgres:16

## 4. Run migrations
python -m alembic upgrade head

## 5. Verify tables
docker exec -it property-auction-db psql -U postgres -d property_auction_db -c "\dt"

Expected: 9 tables including users, properties, auctions, bids, etc.
