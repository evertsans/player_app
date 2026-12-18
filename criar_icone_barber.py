from PIL import Image

# Abre seu PNG baixado
img = Image.open("C:\Projetos\Brisa\ShowDeBola\estrututa projeto\sistema-barbearia\frontend\public\icons\barber01.png")

# Converte para RGBA (garante transparência) e redimensiona para 256x256
img = img.convert("RGBA")
img = img.resize((256, 256), Image.Resampling.LANCZOS)

# Salva como ICO com múltiplos tamanhos
img.save("C:\Projetos\Brisa\ShowDeBola\estrututa projeto\sistema-barbearia\frontend\public\icons\barber01.ico", format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
img.save("C:\Projetos\Brisa\ShowDeBola\estrututa projeto\sistema-barbearia\frontend\public\icons\barber01_preview.png")