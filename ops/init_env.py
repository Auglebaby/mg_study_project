"""Create a fresh, private local configuration. Never replaces an existing file."""
from pathlib import Path
import sys, secrets, os, base64
target=Path(sys.argv[1] if len(sys.argv)>1 else ".env")
with os.fdopen(os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w",encoding="utf8") as fp:
    for key in ("DB_KEY","ROOT_KEY","CACHE_KEY","STORE_KEY","VECTOR_KEY","SIGN","ADMIN_PASS","STAFF_PASS","STUDENT_PASS","CARE_PASS","MANAGER_PASS","SCHOOL_PASS","FINANCE_PASS","PARENT_PASS"):
        fp.write("MX_"+key+"="+secrets.token_urlsafe(24)+"\n")
    fp.write("MX_ADMIN_TOTP="+base64.b32encode(secrets.token_bytes(20)).decode()+"\n")
    fp.write("MX_ENV=private\nMX_MODELS=\nMX_CRM=\nMX_ERP=\nMX_SIS=\nMX_OA=\nMX_NOTIFY=\nMX_ASR=\nMX_TTS=\nMX_OCR=\nMX_EMBED=\nMX_POLICY=\nMX_HTTPS=0\nMX_PUBLIC_ORIGIN=\nMX_TLS_CERT=\nMX_TLS_KEY=\nMX_CONTENT_APPROVED=0\n")
print("已生成独立环境文件。请在本机查看并妥善保管，不要分享该文件。")
