from datetime import datetime
from acom import db
from acom import app
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property
import bcrypt

# Import GMT+2 timezone utilities
try:
    from acom.utils.timezone import now_gmt2_naive
except ImportError:
    # Fallback if utils not available
    def now_gmt2_naive():
        from datetime import datetime, timedelta
        return datetime.utcnow() + timedelta(hours=2)

class User(db.Model):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    user_name = Column(String(100), unique=True, nullable=False)
    _password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default='guard')  # 'admin' or 'guard'


    def __repr__(self):
        return f"<User {self.user_name} - {self.role}>"

class Room(db.Model):
    __tablename__ = 'rooms'

    id = Column(Integer, primary_key=True)
    number = Column(Integer, unique=True, nullable=False)
    occupied = Column(Boolean, default=False)
    locked = Column(Boolean, default=False)
    door_open = Column(Boolean, default=False)  # True = open, False = closed
    occupant_status = Column(String(10), default='out')  # 'in' or 'out'
    last_activity = Column(DateTime, default=now_gmt2_naive)  # Last entry/exit time (GMT+2)

    def __repr__(self):
        return f"<Room {self.number}>"

class AccessLog(db.Model):
    __tablename__ = 'access_logs'

    id = Column(Integer, primary_key=True)
    user_name = Column(String(100), nullable=False)
    method = Column(String(50))
    time = Column(DateTime, default=now_gmt2_naive)  # GMT+2
    status = Column(String(50))  # e.g., 'granted', 'denied'
    room_id = Column(Integer, ForeignKey('rooms.id'))
    room = relationship("Room")

    def __repr__(self):
        return f"<AccessLog {self.user_name} - {self.time}>"


class DailyReport(db.Model):
    __tablename__ = 'daily_reports'

    id = Column(Integer, primary_key=True)
    date = Column(DateTime, unique=True, nullable=False)
    access_attempts = Column(Integer, default=0)
    new_visitors = Column(Integer, default=0)
    occupied_rooms = Column(Integer, default=0)
    total_rooms = Column(Integer, default=0)
    status = Column(String(50), default='Pending')

    def __repr__(self):
        return f"<DailyReport {self.date}>"

    
class BlockedRFIDCard(db.Model):
    __tablename__ = 'blocked_rfid_cards'

    id = Column(Integer, primary_key=True)
    card_id = Column(String(255), unique=True, nullable=False)

    def __repr__(self):
        return f"<BlockedRFIDCard {self.card_id}>"

class AccessCard(db.Model):
    id = Column(Integer, primary_key=True)
    card_id = Column(String(255), unique=True, nullable=False)
    issued_at = Column(DateTime, default=now_gmt2_naive)  # GMT+2
    active = Column(Boolean, default=True)

 
class CardUser(db.Model):
    __tablename__ = 'card_users'

    id = Column(Integer, primary_key=True)
    card_id = Column(String(255), ForeignKey('access_card.card_id'), nullable=False)
    firstname = Column(String(100), nullable=False)
    lastname = Column(String(100), nullable=False)
    prgram = Column(String(100))
    schoolId = Column(String(100), unique=True, nullable=False)
    room_id = Column(Integer, ForeignKey('rooms.id'), nullable=True)  # Allocated room
    card = relationship("AccessCard", backref="card_user", uselist=False)
    room = relationship("Room", backref="card_users")

    def __repr__(self):
        return f"<CardUser {self.firstname} {self.lastname} - {self.card_id}>"

class Visitor(db.Model):
    __tablename__ = 'visitors'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    purpose = Column(String(255), nullable=True)  # Purpose of visit
    expiry = Column(DateTime, nullable=False)
    room_id = Column(Integer, ForeignKey('rooms.id'))
    card_id = Column(String(255), ForeignKey('access_card.card_id'), nullable=False)
    card = relationship("AccessCard", backref='visitor', uselist=False)
    room = relationship("Room")

    def __repr__(self):
        return f"<Visitor {self.name}>"

class LockStatus(db.Model):
    id = Column(Integer, primary_key=True)
    status = Column(Boolean, default=False)