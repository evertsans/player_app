from PIL import Image

# Abre seu PNG baixado
img = Image.open('music-notes.png')

# Converte para RGBA (garante transparência) e redimensiona para 256x256
img = img.convert("RGBA")
img = img.resize((256, 256), Image.Resampling.LANCZOS)

# Salva como ICO com múltiplos tamanhos
img.save('music01.ico', format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
img.save('music01_preview.png')