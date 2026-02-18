from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json
from pathlib import Path

# 创建数据库目录
DB_DIR = Path(__file__).parent.parent.parent / "data"
DB_DIR.mkdir(exist_ok=True)
DB_PATH = DB_DIR / "chat_history.db"

# 创建引擎
engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ConversationModel(Base):
    """对话会话数据库模型"""
    __tablename__ = "conversations"
    
    id = Column(String, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    # 消息以JSON格式存储
    messages_json = Column(Text, default="[]")
    
    def get_messages(self):
        """获取消息列表"""
        try:
            return json.loads(self.messages_json)
        except:
            return []
    
    def set_messages(self, messages):
        """设置消息列表"""
        self.messages_json = json.dumps(messages, ensure_ascii=False, default=str)


class ChatHistoryDB:
    """聊天历史数据库操作类"""
    
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
        # 创建表
        Base.metadata.create_all(bind=engine)
    
    def get_db(self):
        """获取数据库会话"""
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    def get_conversation(self, conversation_id: str):
        """获取会话"""
        db = self.SessionLocal()
        try:
            return db.query(ConversationModel).filter(ConversationModel.id == conversation_id).first()
        finally:
            db.close()
    
    def create_conversation(self, conversation_id: str):
        """创建新会话"""
        db = self.SessionLocal()
        try:
            conversation = ConversationModel(id=conversation_id)
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            return conversation
        finally:
            db.close()
    
    def add_message(self, conversation_id: str, role: str, content: str):
        """添加消息到会话"""
        db = self.SessionLocal()
        try:
            conversation = db.query(ConversationModel).filter(
                ConversationModel.id == conversation_id
            ).first()
            
            if not conversation:
                conversation = ConversationModel(id=conversation_id)
                db.add(conversation)
            
            messages = conversation.get_messages()
            messages.append({
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat()
            })
            conversation.set_messages(messages)
            conversation.updated_at = datetime.now()
            
            db.commit()
            return True
        except Exception as e:
            db.rollback()
            print(f"添加消息失败: {e}")
            return False
        finally:
            db.close()
    
    def get_all_conversations(self):
        """获取所有会话列表"""
        db = self.SessionLocal()
        try:
            conversations = db.query(ConversationModel).order_by(
                ConversationModel.updated_at.desc()
            ).all()
            return [
                {
                    "id": c.id,
                    "created_at": c.created_at.isoformat() if c.created_at else None,
                    "updated_at": c.updated_at.isoformat() if c.updated_at else None,
                    "message_count": len(c.get_messages())
                }
                for c in conversations
            ]
        finally:
            db.close()
    
    def delete_conversation(self, conversation_id: str):
        """删除会话"""
        db = self.SessionLocal()
        try:
            conversation = db.query(ConversationModel).filter(
                ConversationModel.id == conversation_id
            ).first()
            if conversation:
                db.delete(conversation)
                db.commit()
                return True
            return False
        except Exception as e:
            db.rollback()
            print(f"删除会话失败: {e}")
            return False
        finally:
            db.close()


# 数据库实例
db = ChatHistoryDB()
