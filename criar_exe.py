import os
import subprocess
import sys
import shutil
from pathlib import Path

def criar_executavel():
    """Cria executável do player de música"""
    
    print("="*60)
    print("CRIADOR DE EXECUTÁVEL - PLAYER DE MÚSICA")
    print("="*60)
    
    # Verifica se o PyInstaller está instalado
    try:
        import PyInstaller
        print("✅ PyInstaller encontrado")
    except ImportError:
        print("❌ PyInstaller não instalado")
        print("Instalando PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # Nome do arquivo principal
    arquivo_principal = "music_player.py"
    
    if not os.path.exists(arquivo_principal):
        print(f"❌ Arquivo {arquivo_principal} não encontrado!")
        print("Certifique-se de estar na pasta correta.")
        input("Pressione Enter para sair...")
        return
    
    print(f"📁 Arquivo principal: {arquivo_principal}")
    
    # Opções de build
    print("\nOpções de build:")
    print("1. Executável simples (uma pasta)")
    print("2. Executável único (um arquivo .exe)")
    print("3. Executável sem console")
    
    opcao = input("\nEscolha (1-3, padrão=2): ").strip()
    
    # Constrói o comando PyInstaller
    cmd = ["pyinstaller"]
    
    if opcao == "1":
        cmd.append("--onedir")
    else:
        cmd.append("--onefile")  # Padrão
    
    if opcao == "3":
        cmd.append("--windowed")
    
    # Adiciona ícone se existir
    if os.path.exists("music.ico"):
        cmd.extend(["--icon", "music.ico"])
        print("✅ Ícone encontrado e será usado")
    
    # Nome do executável
    nome_exe = "PlayerDeMusica"
    cmd.extend(["--name", nome_exe])
    
    # Adiciona arquivos de dados se necessário
    cmd.extend(["--add-data", "music.ico;."])
    
    # Arquivo principal
    cmd.append(arquivo_principal)
    
    print(f"\n📦 Criando executável: {nome_exe}.exe")
    print(f"Comando: {' '.join(cmd)}")
    
    # Executa o PyInstaller
    try:
        print("\n🔄 Compilando... (pode levar alguns minutos)")
        subprocess.run(cmd, check=True)
        
        # Verifica se o executável foi criado
        if opcao == "1":
            caminho_exe = f"dist/{nome_exe}/{nome_exe}.exe"
        else:
            caminho_exe = f"dist/{nome_exe}.exe"
        
        if os.path.exists(caminho_exe):
            print(f"\n✅ SUCESSO! Executável criado em:")
            print(f"   {os.path.abspath(caminho_exe)}")
            
            # Tamanho do arquivo
            tamanho = os.path.getsize(caminho_exe) / (1024 * 1024)
            print(f"   Tamanho: {tamanho:.2f} MB")
            
            # Pergunta se quer copiar para área de trabalho
            copiar = input("\n📋 Copiar para área de trabalho? (s/n): ").lower().strip()
            if copiar == 's':
                desktop = os.path.join(os.path.expanduser("~"), "Desktop")
                destino = os.path.join(desktop, f"{nome_exe}.exe")
                shutil.copy2(caminho_exe, destino)
                print(f"✅ Copiado para: {destino}")
        
        else:
            print("❌ Executável não foi criado corretamente")
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao criar executável: {e}")
    except Exception as e:
        print(f"❌ Erro: {e}")
    
    print("\n" + "="*60)
    input("Pressione Enter para sair...")

if __name__ == "__main__":
    criar_executavel()