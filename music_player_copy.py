import os
import random
import pygame
import sys
import time
from pathlib import Path
import threading

class MusicPlayer:
    def __init__(self, music_folder):
        """Inicializa o player de música"""
        # Inicializa pygame
        pygame.init()
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=4096)
        
        self.music_folder = Path(music_folder)
        self.playlist = []
        self.current_song_index = 0
        self.is_playing = False
        self.is_paused = False
        self.volume = 0.7  # Volume padrão (70%)
        self.loading = True
        
        # Thread para carregar músicas
        self.load_thread = threading.Thread(target=self.load_music_files)
        self.load_thread.daemon = True
        self.load_thread.start()
        
        # Cores para interface
        self.init_colors()
        
        # Display inicial
        self.clear_screen()
        self.show_welcome()
    
    def init_colors(self):
        """Inicializa cores para terminal"""
        try:
            # Códigos ANSI para cores
            self.COLORS = {
                'HEADER': '\033[95m',
                'BLUE': '\033[94m',
                'CYAN': '\033[96m',
                'GREEN': '\033[92m',
                'YELLOW': '\033[93m',
                'RED': '\033[91m',
                'WHITE': '\033[97m',
                'ENDC': '\033[0m',
                'BOLD': '\033[1m',
                'UNDERLINE': '\033[4m',
                'BG_BLUE': '\033[44m',
                'BG_GREEN': '\033[42m',
                'BG_YELLOW': '\033[43m'
            }
        except:
            # Fallback para terminais sem suporte a cores
            self.COLORS = {k: '' for k in ['HEADER', 'BLUE', 'CYAN', 'GREEN', 'YELLOW', 
                                          'RED', 'WHITE', 'ENDC', 'BOLD', 'UNDERLINE',
                                          'BG_BLUE', 'BG_GREEN', 'BG_YELLOW']}
    
    def clear_screen(self):
        """Limpa a tela do terminal"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def show_welcome(self):
        """Mostra tela de boas-vindas"""
        print(f"{self.COLORS['BOLD']}{self.COLORS['CYAN']}{'='*70}{self.COLORS['ENDC']}")
        print(f"{self.COLORS['BOLD']}{self.COLORS['HEADER']}🎵  PLAYER DE MÚSICA PARA ESTUDOS  🎵{self.COLORS['ENDC']}")
        print(f"{self.COLORS['BOLD']}{self.COLORS['CYAN']}{'='*70}{self.COLORS['ENDC']}")
        print(f"\n{self.COLORS['YELLOW']}Carregando músicas de:{self.COLORS['ENDC']}")
        print(f"{self.COLORS['WHITE']}{self.music_folder}{self.COLORS['ENDC']}")
        print(f"\n{self.COLORS['GREEN']}Aguarde...{self.COLORS['ENDC']}")
        
        # Animação de loading
        self.show_loading()
    
    def show_loading(self):
        """Mostra animação de carregamento"""
        symbols = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        i = 0
        while self.loading:
            print(f"\r{self.COLORS['CYAN']}{symbols[i % len(symbols)]} Buscando músicas... {self.COLORS['ENDC']}", end='')
            time.sleep(0.1)
            i += 1
            if not self.load_thread.is_alive():
                break
    
    def load_music_files(self):
        """Carrega todos os arquivos de música"""
        try:
            # Extensões suportadas pelo pygame
            audio_extensions = {'.mp3', '.wav', '.ogg', '.mid', '.midi'}
            
            # Busca arquivos de música
            for ext in audio_extensions:
                files = list(self.music_folder.rglob(f"*{ext}"))
                files.extend(list(self.music_folder.rglob(f"*{ext.upper()}")))
                self.playlist.extend([f for f in files if f.is_file()])
            
            # Remove duplicados
            self.playlist = list(set(self.playlist))
            
            if not self.playlist:
                print(f"\n{self.COLORS['RED']}❌ Nenhuma música encontrada!{self.COLORS['ENDC']}")
                print(f"{self.COLORS['YELLOW']}Verifique o caminho e os formatos suportados (.mp3, .wav, .ogg, .mid){self.COLORS['ENDC']}")
                time.sleep(3)
                sys.exit(1)
            
            # Embaralha a playlist
            random.shuffle(self.playlist)
            self.loading = False
            
        except Exception as e:
            print(f"\n{self.COLORS['RED']}Erro ao carregar músicas: {e}{self.COLORS['ENDC']}")
            self.loading = False
    
    def display_interface(self):
        """Exibe a interface principal"""
        self.clear_screen()
        
        # Cabeçalho
        print(f"{self.COLORS['BOLD']}{self.COLORS['BG_BLUE']}{self.COLORS['WHITE']}{' '*70}{self.COLORS['ENDC']}")
        print(f"{self.COLORS['BOLD']}{self.COLORS['BG_BLUE']}{self.COLORS['WHITE']}  🎵  PLAYER DE MÚSICA  🎵  {' ' * 40}{self.COLORS['ENDC']}")
        print(f"{self.COLORS['BOLD']}{self.COLORS['BG_BLUE']}{self.COLORS['WHITE']}{' '*70}{self.COLORS['ENDC']}")
        
        # Informações da música atual
        if self.playlist:
            current_song = self.playlist[self.current_song_index]
            song_name = current_song.stem
            folder_name = current_song.parent.name
            
            # Limita o tamanho do nome para caber na tela
            if len(song_name) > 50:
                song_name = song_name[:47] + "..."
            
            print(f"\n{self.COLORS['BOLD']}{self.COLORS['CYAN']}🎶 MÚSICA ATUAL:{self.COLORS['ENDC']}")
            print(f"{self.COLORS['GREEN']}┌{'─'*68}┐{self.COLORS['ENDC']}")
            print(f"{self.COLORS['GREEN']}│{self.COLORS['ENDC']} {self.COLORS['WHITE']}{song_name:<66}{self.COLORS['ENDC']} {self.COLORS['GREEN']}│{self.COLORS['ENDC']}")
            print(f"{self.COLORS['GREEN']}│{self.COLORS['ENDC']} {self.COLORS['YELLOW']}Pasta: {folder_name:<60}{self.COLORS['ENDC']} {self.COLORS['GREEN']}│{self.COLORS['ENDC']}")
            print(f"{self.COLORS['GREEN']}└{'─'*68}┘{self.COLORS['ENDC']}")
            
            # Barra de progresso
            progress = f"{self.current_song_index + 1}/{len(self.playlist)}"
            print(f"\n{self.COLORS['YELLOW']}📊 Progresso: {progress} músicas{self.COLORS['ENDC']}")
            
            # Barra de volume
            volume_bar = "█" * int(self.volume * 20) + "░" * (20 - int(self.volume * 20))
            print(f"{self.COLORS['CYAN']}🔊 Volume: [{volume_bar}] {int(self.volume * 100)}%{self.COLORS['ENDC']}")
        
        # Status de reprodução
        status_color = self.COLORS['GREEN'] if self.is_playing else self.COLORS['RED']
        status_icon = "▶" if self.is_playing and not self.is_paused else "⏸" if self.is_paused else "⏹"
        status_text = "TOCANDO" if self.is_playing and not self.is_paused else "PAUSADO" if self.is_paused else "PARADO"
        
        print(f"\n{status_color}{status_icon} Status: {status_text}{self.COLORS['ENDC']}")
        
        # Comandos
        print(f"\n{self.COLORS['BOLD']}{self.COLORS['WHITE']}📋 COMANDOS:{self.COLORS['ENDC']}")
        print(f"{self.COLORS['GREEN']}[ESPACO] {self.COLORS['WHITE']}Play/Pausa")
        print(f"{self.COLORS['GREEN']}[S] {self.COLORS['WHITE']}Parar")
        print(f"{self.COLORS['GREEN']}[N] {self.COLORS['WHITE']}Próxima música")
        print(f"{self.COLORS['GREEN']}[P] {self.COLORS['WHITE']}Música anterior")
        print(f"{self.COLORS['GREEN']}[+] {self.COLORS['WHITE']}Aumentar volume")
        print(f"{self.COLORS['GREEN']}[-] {self.COLORS['WHITE']}Diminuir volume")
        print(f"{self.COLORS['GREEN']}[R] {self.COLORS['WHITE']}Embaralhar playlist")
        print(f"{self.COLORS['GREEN']}[I] {self.COLORS['WHITE']}Informações detalhadas")
        print(f"{self.COLORS['GREEN']}[Q] {self.COLORS['WHITE']}Sair")
        print(f"{self.COLORS['YELLOW']}{'='*70}{self.COLORS['ENDC']}")
    
    def play_music(self):
        """Inicia a reprodução da música atual"""
        if not self.playlist:
            return
        
        try:
            # Carrega a música
            current_song = self.playlist[self.current_song_index]
            pygame.mixer.music.load(str(current_song))
            pygame.mixer.music.set_volume(self.volume)
            pygame.mixer.music.play()
            
            self.is_playing = True
            self.is_paused = False
            
            # Atualiza a interface
            self.display_interface()
            
            print(f"{self.COLORS['GREEN']}▶ Iniciando reprodução...{self.COLORS['ENDC']}")
            
        except pygame.error as e:
            print(f"{self.COLORS['RED']}❌ Erro ao tocar música: {e}{self.COLORS['ENDC']}")
            print(f"{self.COLORS['YELLOW']}Tentando próxima música...{self.COLORS['ENDC']}")
            self.next_song()
        except Exception as e:
            print(f"{self.COLORS['RED']}❌ Erro: {e}{self.COLORS['ENDC']}")
    
    def toggle_pause(self):
        """Alterna entre pausar e retomar"""
        if not self.is_playing:
            if not self.playlist:
                return
            self.play_music()
        elif self.is_paused:
            pygame.mixer.music.unpause()
            self.is_paused = False
            print(f"{self.COLORS['GREEN']}▶ Retomando reprodução{self.COLORS['ENDC']}")
        else:
            pygame.mixer.music.pause()
            self.is_paused = True
            print(f"{self.COLORS['YELLOW']}⏸ Reprodução pausada{self.COLORS['ENDC']}")
    
    def stop_music(self):
        """Para a reprodução"""
        pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        print(f"{self.COLORS['RED']}⏹ Reprodução parada{self.COLORS['ENDC']}")
    
    def next_song(self):
        """Próxima música"""
        if not self.playlist:
            return
        
        self.current_song_index = (self.current_song_index + 1) % len(self.playlist)
        
        if self.is_playing:
            self.play_music()
        else:
            self.display_interface()
            print(f"{self.COLORS['CYAN']}⏭ Próxima música selecionada{self.COLORS['ENDC']}")
    
    def previous_song(self):
        """Música anterior"""
        if not self.playlist:
            return
        
        self.current_song_index = (self.current_song_index - 1) % len(self.playlist)
        
        if self.is_playing:
            self.play_music()
        else:
            self.display_interface()
            print(f"{self.COLORS['CYAN']}⏮ Música anterior selecionada{self.COLORS['ENDC']}")
    
    def change_volume(self, delta):
        """Altera o volume"""
        new_volume = self.volume + delta
        self.volume = max(0.0, min(1.0, new_volume))
        pygame.mixer.music.set_volume(self.volume)
        
        action = "aumentado" if delta > 0 else "diminuído"
        print(f"{self.COLORS['CYAN']}🔊 Volume {action} para {int(self.volume * 100)}%{self.COLORS['ENDC']}")
        self.display_interface()
    
    def shuffle_playlist(self):
        """Embaralha a playlist"""
        if not self.playlist:
            return
        
        current_song = self.playlist[self.current_song_index]
        random.shuffle(self.playlist)
        
        # Mantém a música atual na mesma posição? Não, vamos deixar totalmente aleatório
        # Mas vamos tocar a primeira da nova ordem
        self.current_song_index = 0
        
        print(f"{self.COLORS['GREEN']}🔀 Playlist embaralhada! {len(self.playlist)} músicas{self.COLORS['ENDC']}")
        
        if self.is_playing:
            self.play_music()
        else:
            self.display_interface()
    
    def show_song_info(self):
        """Mostra informações detalhadas da música"""
        if not self.playlist:
            return
        
        current_song = self.playlist[self.current_song_index]
        
        self.clear_screen()
        print(f"{self.COLORS['BOLD']}{self.COLORS['CYAN']}{'='*70}{self.COLORS['ENDC']}")
        print(f"{self.COLORS['BOLD']}{self.COLORS['HEADER']}📄 INFORMAÇÕES DA MÚSICA{self.COLORS['ENDC']}")
        print(f"{self.COLORS['BOLD']}{self.COLORS['CYAN']}{'='*70}{self.COLORS['ENDC']}")
        
        print(f"\n{self.COLORS['GREEN']}Nome: {self.COLORS['WHITE']}{current_song.stem}{self.COLORS['ENDC']}")
        print(f"{self.COLORS['GREEN']}Caminho completo: {self.COLORS['WHITE']}{current_song}{self.COLORS['ENDC']}")
        print(f"{self.COLORS['GREEN']}Pasta: {self.COLORS['WHITE']}{current_song.parent}{self.COLORS['ENDC']}")
        print(f"{self.COLORS['GREEN']}Tamanho: {self.COLORS['WHITE']}{current_song.stat().st_size / (1024*1024):.2f} MB{self.COLORS['ENDC']}")
        print(f"{self.COLORS['GREEN']}Posição na playlist: {self.COLORS['WHITE']}{self.current_song_index + 1}/{len(self.playlist)}{self.COLORS['ENDC']}")
        
        print(f"\n{self.COLORS['YELLOW']}Pressione qualquer tecla para voltar...{self.COLORS['ENDC']}")
        input()
        self.display_interface()
    
    def run(self):
        """Executa o player"""
        # Aguarda carregamento das músicas
        while self.loading:
            time.sleep(0.1)
        
        if not self.playlist:
            print(f"{self.COLORS['RED']}Nenhuma música para reproduzir.{self.COLORS['ENDC']}")
            return
        
        # Exibe interface inicial
        self.display_interface()
        print(f"{self.COLORS['GREEN']}✅ {len(self.playlist)} músicas carregadas!{self.COLORS['ENDC']}")
        print(f"{self.COLORS['YELLOW']}Pressione ESPAÇO para começar a tocar{self.COLORS['ENDC']}")
        
        # Inicia thread para verificar fim da música
        def check_music_end():
            while True:
                if self.is_playing and not self.is_paused and not pygame.mixer.music.get_busy():
                    # Música terminou, tocar próxima
                    self.next_song()
                time.sleep(0.5)
        
        end_checker = threading.Thread(target=check_music_end)
        end_checker.daemon = True
        end_checker.start()
        
        # Loop principal
        while True:
            try:
                # Para Windows
                if os.name == 'nt':
                    import msvcrt
                    if msvcrt.kbhit():
                        key = msvcrt.getch().decode('utf-8', errors='ignore').lower()
                        
                        if key == ' ':
                            self.toggle_pause()
                        elif key == 's':
                            self.stop_music()
                        elif key == 'n':
                            self.next_song()
                        elif key == 'p':
                            self.previous_song()
                        elif key == '+':
                            self.change_volume(0.1)
                        elif key == '-':
                            self.change_volume(-0.1)
                        elif key == 'r':
                            self.shuffle_playlist()
                        elif key == 'i':
                            self.show_song_info()
                        elif key == 'q':
                            print(f"\n{self.COLORS['YELLOW']}🎶 Até logo! Obrigado por usar o player. 🎶{self.COLORS['ENDC']}")
                            self.stop_music()
                            pygame.quit()
                            sys.exit(0)
                        
                        # Atualiza interface após comando
                        self.display_interface()
                
                time.sleep(0.1)
                
            except KeyboardInterrupt:
                print(f"\n{self.COLORS['YELLOW']}🎶 Encerrando player... 🎶{self.COLORS['ENDC']}")
                self.stop_music()
                pygame.quit()
                sys.exit(0)
            except Exception as e:
                print(f"{self.COLORS['RED']}Erro: {e}{self.COLORS['ENDC']}")
                time.sleep(1)

def main():
    """Função principal"""
    print(f"{'='*70}")
    print(f"PLAYER DE MÚSICA PARA ESTUDOS")
    print(f"{'='*70}")
    
    # Caminho padrão para músicas no Windows
    default_music_folder = os.path.join(os.path.expanduser("~"), "Music")
    
    # Verifica se a pasta padrão existe
    if not os.path.exists(default_music_folder):
        default_music_folder = os.path.expanduser("~")  # Pasta do usuário
    
    print(f"\nPasta padrão: {default_music_folder}")
    print("\nDigite o caminho da sua pasta de músicas")
    print("ou pressione Enter para usar a pasta padrão")
    
    user_input = input("\nCaminho: ").strip()
    
    if user_input:
        music_folder = user_input
    else:
        music_folder = default_music_folder
    
    # Verifica se o caminho existe
    if not os.path.exists(music_folder):
        print(f"\n❌ Caminho não encontrado: {music_folder}")
        print("Usando pasta atual como alternativa.")
        music_folder = "."
    
    # Cria e executa o player
    player = MusicPlayer(music_folder)
    player.run()

if __name__ == "__main__":
    main()