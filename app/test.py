# storage lib

from pathlib import Path
import shutil
import io
P_DIR = Path(__file__).resolve().parents[0]

print(P_DIR)
destdir = P_DIR / "letsee"
# print(dir)
destdir.mkdir(exist_ok=True)
def saveFile(fileStream,filename):
  nPath = destdir / filename 
  
  with nPath.open('wb') as buffer:
      shutil.copyfileobj(fileStream,buffer)
    
  return  nPath

mockUpload = io.BytesIO(b"this is nothing but test hello and world see u soon")

saved_path = saveFile(mockUpload,'test.txt')
print(saved_path)

  

   
      
