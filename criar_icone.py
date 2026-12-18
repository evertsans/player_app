"""
Cria um ícone musical personalizado para o player
"""
from PIL import Image, ImageDraw
import os

def criar_icone():
    print("🎨 Criando ícone personalizado...")
    
    # Cria imagem 256x256 com fundo circular
    size = 256
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Fundo circular azul (mesma cor do accent do player)
    draw.ellipse([8, 8, size-8, size-8], fill=(30, 30, 46, 255))  # Fundo escuro
    draw.ellipse([16, 16, size-16, size-16], fill=(137, 180, 250, 255))  # Accent azul
    
    # Nota musical em branco
    # Corpo da nota (elipse)
    draw.ellipse([70, 130, 150, 210], fill=(30, 30, 46, 255))
    draw.ellipse([80, 140, 140, 200], fill=(137, 180, 250, 255))
    
    # Haste da nota
    draw.rectangle([145, 70, 165, 190], fill=(30, 30, 46, 255))
    draw.rectangle([150, 75, 160, 185], fill=(137, 180, 250, 255))
    
    # Bandeira da nota (curva)
    draw.polygon([
        (160, 70), (200, 85), (200, 105), (160, 90)
    ], fill=(30, 30, 46, 255))
    
    # Adiciona contorno para destaque
    draw.ellipse([70, 130, 150, 210], outline=(30, 30, 46, 255), width=3)
    
    # Salva em vários tamanhos dentro do .ico
    img.save('music.ico', 
             format='ICO',
             sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    
    print("✅ Ícone criado: music.ico")
    
    # Também salva como PNG para preview
    img.save('music_preview.png')
    print("✅ Preview salvo: music_preview.png")
    print("\n💡 Abra music_preview.png para ver como ficou!")

if __name__ == "__main__":
    try:
        criar_icone()
    except ImportError:
        print("❌ Pillow não instalado!")
        print("Install com: py -3.12 -m pip install pillow")