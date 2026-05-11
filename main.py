from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

SQLALCHEMY_DATABASE_URL = "sqlite:///./todo_app.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class TaskTable(Base):
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    task = Column(String)
    description = Column(String, nullable=True)
    is_complete = Column(Boolean, default=False)

Base.metadata.create_all(bind=engine)

# 3. Pydantic Model (The Data Schema)
class Details(BaseModel):
    task: str
    description: str | None = None
    is_complete: bool | None = False

    class Config:
        from_attributes = True

# 4. FastAPI Setup
app = FastAPI()

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"Welcome": "to your SQLite-powered FastAPI!"}

@app.post("/items/{item_id}")
def create_item(item_id: int, details: Details, db: Session = Depends(get_db)):
    db_item = TaskTable(id=item_id, **details.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

@app.get("/items/{item_id}")
def get_item(item_id: int, db: Session = Depends(get_db)):
    item = db.query(TaskTable).filter(TaskTable.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.put("/items/{item_id}")
def update_item(item_id: int, details: Details, db: Session = Depends(get_db)):
    db_item = db.query(TaskTable).filter(TaskTable.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    db_item.task = details.task
    db_item.description = details.description
    db_item.is_complete = details.is_complete
    
    db.commit()
    return {"message": "Updated successfully", "item": db_item}

@app.delete("/items/{item_id}")
def delete_item(item_id: int, db: Session = Depends(get_db)):
    db_item = db.query(TaskTable).filter(TaskTable.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    db.delete(db_item)
    db.commit()
    return {"message": f"Item {item_id} deleted."}

@app.get("/items/")
def get_all_items(
    is_complete: bool | None = None, 
    task_search: str | None = None, 
    db: Session = Depends(get_db)
):
    query = db.query(TaskTable)

    if is_complete is not None:
        query = query.filter(TaskTable.is_complete == is_complete)

    if task_search:
        query = query.filter(TaskTable.task.ilike(f"%{task_search}%"))

    return query.all()