import json
import os
import sqlite3
import time
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator
from .engine import ALIASES, NOTICE, RULES, SYMPTOMS, infer

ROOT = Path(__file__).resolve().parents[1]

@contextmanager
def connect():
    path = Path(os.environ.get('HEALTH_DB_PATH', str(ROOT / 'data/history.db')))
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS history (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL)')
    try:
        with db:
            yield db
    finally:
        db.close()

@asynccontextmanager
async def lifespan(app):
    with connect() as db:
        db.execute('SELECT 1')
    yield

app = FastAPI(title='可解释健康信息助手 · 教学版', version='0.1.0', lifespan=lifespan)

class InferenceRequest(BaseModel):
    symptoms: list[str] = Field(min_length=1, max_length=30)
    save_history: bool = False

    @field_validator('symptoms')
    @classmethod
    def validate_symptoms(cls, value):
        if any(not x.strip() or len(x) > 30 for x in value):
            raise ValueError('症状不能为空，且每项不超过30字')
        return value

@app.get('/', include_in_schema=False)
def home():
    return FileResponse(ROOT / 'app/index.html')

@app.get('/api/health')
def health():
    return {'status': 'ok', 'version': '0.1.0', 'mode': 'rules-only'}

@app.get('/api/symptoms')
def symptoms():
    return {'symptoms': SYMPTOMS, 'aliases': ALIASES, 'rule_count': len(RULES), 'notice': NOTICE}

@app.post('/api/infer')
def run_inference(body: InferenceRequest):
    started = time.perf_counter()
    try:
        result = infer(body.symptoms)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    result.update(id=str(uuid4()), created_at=datetime.now(timezone.utc).isoformat(),
                  elapsed_ms=round((time.perf_counter()-started)*1000, 3), saved=body.save_history)
    if body.save_history:
        with connect() as db:
            db.execute('INSERT INTO history VALUES (?, ?, ?)', (result['id'], result['created_at'], json.dumps(result, ensure_ascii=False)))
    return result

@app.get('/api/history')
def history(limit: int = Query(20, ge=1, le=100)):
    with connect() as db:
        rows = db.execute('SELECT payload FROM history ORDER BY created_at DESC LIMIT ?', (limit,)).fetchall()
    return {'items': [json.loads(row[0]) for row in rows]}

@app.delete('/api/history/{record_id}', status_code=204)
def delete_history(record_id: str):
    with connect() as db:
        cursor = db.execute('DELETE FROM history WHERE id=?', (record_id,))
        if cursor.rowcount == 0:
            raise HTTPException(404, '记录不存在')
