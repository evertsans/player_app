# @CodeScene(disable:"Overall Code Complexity")
#!/usr/bin/env python3
"""
PLAYER DE MÚSICA COMPLETO
Autor: Estudante de Programação
Data: 2024
"""
import os
import random
import time
import sys
from pathlib import Path

class MusicPlayer:
    def __init__(self):
        self.musicas = []
        self.indice = 0
        self.pasta = ""
        
    def buscar_musicas(self, caminho):
        """Busca todas as músicas na pasta"""
        print(f"\n🔍 Buscando músicas em: {caminho}")
        
        if not os.path.exists(caminho):
            print(f"❌ ERRO: Pasta não existe!")
            return False
        
        formatos = ('.mp3', '.wav', '.ogg', '.m4a', '.flac')
        encontradas = 0
        
        for formato in formatos:
            for raiz, _, arquivos in os.walk(caminho):
                for arquivo in arquivos:
                    if arquivo.lower().endswith(formato):
                        caminho_completo = os.path.join(raiz, arquivo)
                        self.musicas.append(caminho_completo)
                        encontradas += 1
        
        if encontradas == 0:
            print("❌ Nenhuma música encontrada!")
            print("Formatos suportados: .mp3, .wav, .ogg, .m4a, .flac")
            return False
        
        print(f"✅ {encontradas} músicas encontradas!")
        random.shuffle(self.musicas)
        self.pasta = caminho
        return True
    
    def tocar_atual(self):
        """Toca a música atual"""
        if not self.musicas:
            return False
        
        musica = self.musicas[self.indice]
        nome = os.path.basename(musica)
        
        print(f"\n{'='*60}")
        print(f"🎵 TOCANDO: {nome}")
        print(f"📊 Posição: {self.indice + 1}/{len(self.musicas)}")
        print(f"{'='*60}")
        
        # No Windows, usa os.startfile
        try:
            os.startfile(musica)
            return True
        except Exception as e:
            print(f"❌ Erro ao tocar: {e}")
            return False
    
    def parar(self):
        """Tenta parar a reprodução"""
        try:
            if sys.platform == "win32":
                import subprocess
                subprocess.run(['taskkill', '/F', '/IM', 'wmplayer.exe'], 
                              capture_output=True, shell=True)
                subprocess.run(['taskkill', '/F', '/IM', 'music.exe'], 
                              capture_output=True, shell=True)
        except:
            pass
    
    def proxima(self):
        """Próxima música"""
        self.parar()
        time.sleep(0.5)
        self.indice = (self.indice + 1) % len(self.musicas)
        return self.tocar_atual()
    
    def anterior(self):
        """Música anterior"""
        self.parar()
        time.sleep(0.5)
        self.indice = (self.indice - 1) % len(self.musicas)
        return self.tocar_atual()
    
    def embaralhar(self):
        """Embaralha a playlist"""
        if len(self.musicas) > 1:
            atual = self.musicas[self.indice]
            random.shuffle(self.musicas)
            
            # Mantém a atual no começo
            if atual in self.musicas:
                idx = self.musicas.index(atual)
                self.musicas.pop(idx)
                self.musicas.insert(0, atual)
                self.indice = 0
            
            print("\n🔀 Playlist embaralhada!")
            return True
        return False
    
    def mostrar_info(self):
        """Mostra informações"""
        if self.musicas:
            print(f"\n📋 INFORMAÇÕES:")
            print(f"   Músicas totais: {len(self.musicas)}")
            print(f"   Pasta: {self.pasta}")
            print(f"   Posição atual: {self.indice + 1}")
            
            if self.indice < len(self.musicas):
                atual = self.musicas[self.indice]
                print(f"   Música atual: {os.path.basename(atual)}")
                print(f"   Caminho: {atual}")

def mostrar_menu():
    """Mostra o menu de comandos"""
    print("\n" + "="*60)
    print("🎵 PLAYER DE MÚSICA PARA ESTUDOS")
    print("="*60)
    print("\nCOMANDOS DISPONÍVEIS:")
    print("  [N] - Próxima música")
    print("  [P] - Música anterior")
    print("  [S] - Parar música atual")
    print("  [R] - Embaralhar playlist")
    print("  [I] - Mostrar informações")
    print("  [Q] - Sair do programa")
    print("="*60)

def obter_pasta_inicial():
    """Pergunta ou detecta a pasta de músicas"""
    # Pasta padrão do Windows
    pasta_padrao = os.path.join(os.environ.get('USERPROFILE', ''), 'Music')
    
    if os.path.exists(pasta_padrao):
        print(f"\nPasta de músicas padrão detectada: {pasta_padrao}")
        usar_padrao = input("Usar esta pasta? (S/N): ").upper().strip()
        
        if usar_padrao == 'S' or usar_padrao == '':
            return pasta_padrao
    
    print("\n📁 Digite o caminho da pasta com suas músicas")
    print("   Exemplos:")
    print("   - D:\\Musicas")
    print("   - C:\\Users\\SeuNome\\Music")
    print("   - .  (pasta atual)")
    
    while True:
        caminho = input("\nCaminho: ").strip()
        
        if not caminho:
            caminho = "."
        
        if os.path.exists(caminho):
            return caminho
        else:
            print(f"❌ Caminho não existe: {caminho}")
            print("   Tente novamente...")

def main():
    """Função principal"""
    print("\n" + "="*60)
    print("        PLAYER DE MÚSICA PARA ESTUDOS")
    print("        Versão: 2.0 - Executável")
    print("="*60)
    
    # Cria o player
    player = MusicPlayer()
    
    # Obtém a pasta de músicas
    pasta = obter_pasta_inicial()
    
    # Busca músicas
    if not player.buscar_musicas(pasta):
        input("\nPressione Enter para sair...")
        return
    
    # Toca a primeira música
    if not player.tocar_atual():
        print("❌ Não foi possível tocar a primeira música")
        input("Pressione Enter para sair...")
        return
    
    # Mostra menu
    mostrar_menu()
    
    # Loop principal
    try:
        while True:
            # Para Windows, detecta teclas
            if sys.platform == "win32":
                try:
                    import msvcrt
                    if msvcrt.kbhit():
                        tecla = msvcrt.getch().decode('utf-8', errors='ignore').upper()
                        
                        if tecla == 'N':
                            player.proxima()
                        elif tecla == 'P':
                            player.anterior()
                        elif tecla == 'S':
                            player.parar()
                            print("\n⏹ Música parada")
                        elif tecla == 'R':
                            player.embaralhar()
                        elif tecla == 'I':
                            player.mostrar_info()
                        elif tecla == 'Q':
                            print("\n🎶 Obrigado por usar o Player! Até logo! 🎶")
                            player.parar()
                            break
                except:
                    # Se não conseguir detectar teclas, usa input
                    pass
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\n\n🎶 Player interrompido. Até logo!")
        player.parar()
    
    input("\nPressione Enter para fechar...")

if __name__ == "__main__":
    # Configura encoding para Windows
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    main()