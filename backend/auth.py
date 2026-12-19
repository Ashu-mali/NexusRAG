import os,hashlib,hmac,secrets,time,uuid
import jwt
from fastapi import HTTPException,Depends
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from pydantic import BaseModel,Field
from sqlalchemy.exc import IntegrityError
from storage import db,execute
bearer=HTTPBearer(auto_error=False)
_ephemeral=secrets.token_hex(32)
def secret():return os.getenv('NEXUS_SECRET') or _ephemeral
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=254,pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    password:str=Field(min_length=10,max_length=128)
def digest(password,salt):return hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1).hex()
def token(uid):return {'token':jwt.encode({'sub':uid,'exp':int(time.time())+3600,'iss':'nexusrag'},secret(),algorithm='HS256')}
def register(q:Credentials):
    uid=str(uuid.uuid4());salt=secrets.token_bytes(16)
    try:
        with db() as c:execute(c,'INSERT INTO users VALUES(:id,:email,:password)',id=uid,email=q.email.lower(),password=salt.hex()+':'+digest(q.password,salt))
    except IntegrityError:raise HTTPException(409,'Account already exists')
    return token(uid)
def login(q:Credentials):
    with db() as c:r=execute(c,'SELECT * FROM users WHERE email=:email',email=q.email.lower()).mappings().first()
    salt,expected=r['password'].split(':') if r else ('00'*16,'00'*64)
    valid=hmac.compare_digest(digest(q.password,bytes.fromhex(salt)),expected)
    if not r or not valid:raise HTTPException(401,'Invalid credentials')
    return token(r['id'])
def owner(auth:HTTPAuthorizationCredentials=Depends(bearer)):
    try:
        uid=jwt.decode(auth.credentials,secret(),algorithms=['HS256'],issuer='nexusrag',options={'require':['exp','sub','iss']})['sub']
        with db() as c:exists=execute(c,'SELECT id FROM users WHERE id=:id',id=uid).first()
        if exists:return uid
    except (jwt.PyJWTError,AttributeError):pass
    raise HTTPException(401,'Authentication required')
