import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, relationship

from config import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


# ── Models ──────────────────────────────────────────────────────────


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(Text, unique=True, nullable=False)
    password_hash = Column(Text)
    # Kalshi auth is handled server-side via RSA key in config
    sports_preferences = Column(ARRAY(Text), default=list)
    default_stake_cents = Column(Integer, default=2500)
    min_edge_threshold = Column(Float, default=0.07)
    autopilot_enabled = Column(Boolean, default=False)
    autopilot_min_confidence = Column(Text, default="high")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    positions = relationship("Position", back_populates="user")
    alerts = relationship("Alert", back_populates="user")


class Market(Base):
    __tablename__ = "markets"

    id = Column(Text, primary_key=True)
    question = Column(Text, nullable=False)
    sport = Column(Text)
    teams = Column(ARRAY(Text))
    yes_price = Column(Float)
    no_price = Column(Float)
    volume = Column(Integer)
    closes_at = Column(DateTime(timezone=True))
    status = Column(Text, default="open")
    resolution = Column(Text)
    last_fetched_at = Column(DateTime(timezone=True), server_default=func.now())

    analyses = relationship("MarketAnalysis", back_populates="market")


class MarketAnalysis(Base):
    __tablename__ = "market_analysis"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    market_id = Column(Text, ForeignKey("markets.id"))
    model_probability = Column(Float)
    confidence = Column(Text)
    edge = Column(Float)
    ev = Column(Float)
    kelly_fraction = Column(Float)
    signal = Column(Text)
    key_factors = Column(JSONB)
    reasoning = Column(Text)
    research_brief = Column(JSONB)
    agent_tool_calls = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    market = relationship("Market", back_populates="analyses")


class Position(Base):
    __tablename__ = "positions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    market_id = Column(Text, ForeignKey("markets.id"))
    analysis_id = Column(UUID(as_uuid=True), ForeignKey("market_analysis.id"))
    side = Column(Text, nullable=False)
    entry_price = Column(Float, nullable=False)
    stake_cents = Column(Integer, nullable=False)
    num_contracts = Column(Integer, nullable=False)
    current_price = Column(Float)
    unrealized_pnl_cents = Column(Integer)
    status = Column(Text, default="open")
    close_price = Column(Float)
    realized_pnl_cents = Column(Integer)
    kalshi_order_id = Column(Text)
    opened_at = Column(DateTime(timezone=True), server_default=func.now())
    closed_at = Column(DateTime(timezone=True))

    user = relationship("User", back_populates="positions")
    market = relationship("Market")
    analysis = relationship("MarketAnalysis")
    alerts = relationship("Alert", back_populates="position")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    position_id = Column(UUID(as_uuid=True), ForeignKey("positions.id"), nullable=True)
    market_id = Column(Text, ForeignKey("markets.id"), nullable=True)
    type = Column(Text, nullable=False)
    severity = Column(Text, nullable=False)
    message = Column(Text, nullable=False)
    action_options = Column(JSONB)
    is_read = Column(Boolean, default=False)
    is_acted_on = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="alerts")
    position = relationship("Position", back_populates="alerts")


class TradeOutcome(Base):
    __tablename__ = "trade_outcomes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    position_id = Column(UUID(as_uuid=True), ForeignKey("positions.id"))
    market_id = Column(Text)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    model_probability = Column(Float)
    entry_price = Column(Float)
    side = Column(Text)
    resolution = Column(Text)
    was_correct = Column(Boolean)
    pnl_cents = Column(Integer)
    brier_score = Column(Float)
    resolved_at = Column(DateTime(timezone=True))


# ── Helpers ─────────────────────────────────────────────────────────


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session
