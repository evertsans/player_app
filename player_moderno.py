"""
PLAYER DE MÚSICA MODERNO - CustomTkinter
Com barra de progresso real e ícone personalizado
"""
import os
import random
import sys
import subprocess
import threading
import time
from pathlib import Path
import json

# CustomTkinter
try:
    import customtkinter as ctk
except ImportError:
    print("❌ CustomTkinter não instalado!")
    print("Instale com: py -3.12 -m pip install customtkinter")
    sys.exit(1)

# Pygame para reprodução
try:
    import pygame
    pygame.mixer.init()
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False
    print("⚠️  Pygame não encontrado - modo compatibilidade")

# Mutagen para duração das músicas
try:
    from mutagen.mp3 import MP3
    from mutagen.wave import WAVE
    from mutagen.flac import FLAC
    from mutagen.oggvorbis import OggVorbis
    from mutagen.mp4 import MP4
    MUTAGEN_OK = True
except ImportError:
    MUTAGEN_OK = False
    print("⚠️  Mutagen não instalado - barra de progresso simplificada")
    print("   Instale com: py -3.12 -m pip install mutagen")

# Configuração do tema
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class Cores:
    BG_DARK = "#1e1e2e"
    BG_MEDIUM = "#282838"
    BG_LIGHT = "#313145"
    ACCENT = "#89b4fa"
    ACCENT_HOVER = "#74a8f0"
    TEXT = "#cdd6f4"
    TEXT_DIM = "#7f849c"
    SUCCESS = "#a6e3a1"
    DANGER = "#f38ba8"
    WARNING = "#f9e2af"

class PlayerModerno(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configurações da janela
        self.title("🎵 Player de Música para Estudos")
        self.geometry("850x700")
        self.minsize(750, 650)
        
        # Tenta aplicar ícone
        self.aplicar_icone()
        
        # Variáveis de controle
        self.playlist = []
        self.playlist_original = []
        self.indice_atual = 0
        self.tocando = False
        self.pausado = False
        self.volume = 0.7
        self.pasta_musicas = ""
        self.rodando = True
        self.modo_aleatorio = True
        self.duracao_atual = 0
        self.posicao_atual = 0
        self.atualizando_progresso = False
        self.config_file = "player_config.json"
        
        # Carrega configurações salvas
        self.carregar_config()
        
        # Cria a interface
        self.criar_interface()
        
        # Configura fechamento
        self.protocol("WM_DELETE_WINDOW", self.ao_fechar)
        
        # Inicia thread de verificação de música
        if PYGAME_OK:
            self.thread_progresso = threading.Thread(target=self.monitorar_progresso, daemon=True)
            self.thread_progresso.start()
        
        # Atalhos de teclado
        self.bind('<space>', lambda e: self.toggle_play())
        self.bind('<Right>', lambda e: self.proxima())
        self.bind('<Left>', lambda e: self.anterior())
        self.bind('<Control-o>', lambda e: self.escolher_pasta())
        self.bind('<Escape>', lambda e: self.ao_fechar())
        
        # Status inicial
        if PYGAME_OK and MUTAGEN_OK:
            self.atualizar_status("✅ Todos os recursos disponíveis")
        elif PYGAME_OK:
            self.atualizar_status("✅ Pygame OK - barra de progresso simplificada")
        else:
            self.atualizar_status("ℹ️  Modo compatibilidade")
        
        # Tenta carregar pasta anterior
        self.after(500, self.carregar_pasta_anterior)
    
    def aplicar_icone(self):
        """Aplica ícone personalizado"""
        try:
            if os.path.exists('music.ico'):
                # Windows
                if sys.platform == "win32":
                    self.iconbitmap('music.ico')
                # Linux/Mac - usar PhotoImage
                else:
                    from tkinter import PhotoImage
                    icon = PhotoImage(file='music_preview.png') if os.path.exists('music_preview.png') else None
                    if icon:
                        self.iconphoto(True, icon)
        except Exception as e:
            print(f"Aviso: não foi possível aplicar ícone: {e}")
    
    def carregar_config(self):
        """Carrega configurações salvas"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.volume = config.get('volume', 0.7)
                    self.modo_aleatorio = config.get('modo_aleatorio', True)
                    self.pasta_musicas = config.get('pasta_musicas', '')
        except Exception as e:
            print(f"Aviso: erro ao carregar config: {e}")
    
    def salvar_config(self):
        """Salva configurações"""
        try:
            config = {
                'volume': self.volume,
                'modo_aleatorio': self.modo_aleatorio,
                'pasta_musicas': self.pasta_musicas,
            }
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"Aviso: erro ao salvar config: {e}")
    
    def criar_interface(self):
        """Cria toda a interface"""
        
        # ===== CABEÇALHO =====
        header = ctk.CTkFrame(self, height=90, corner_radius=0, fg_color=Cores.BG_MEDIUM)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header,
            text="🎵  Player de Música para Estudos",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=Cores.TEXT
        ).pack(pady=(15, 0))
        
        self.lbl_pasta = ctk.CTkLabel(
            header,
            text="Nenhuma pasta selecionada",
            font=ctk.CTkFont(size=11),
            text_color=Cores.TEXT_DIM
        )
        self.lbl_pasta.pack()
        
        # ===== CARD DA MÚSICA ATUAL =====
        card = ctk.CTkFrame(self, corner_radius=15, fg_color=Cores.BG_MEDIUM)
        card.pack(fill='x', padx=25, pady=(20, 10))
        
        # Ícone musical
        icone_frame = ctk.CTkFrame(card, width=110, height=110, 
                                    corner_radius=15, fg_color=Cores.BG_LIGHT)
        icone_frame.pack(side='left', padx=20, pady=20)
        icone_frame.pack_propagate(False)
        
        self.lbl_icone = ctk.CTkLabel(
            icone_frame,
            text="🎵",
            font=ctk.CTkFont(size=50),
            text_color=Cores.ACCENT
        )
        self.lbl_icone.place(relx=0.5, rely=0.5, anchor='center')
        
        # Info da música
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side='left', fill='both', expand=True, 
                       padx=10, pady=20)
        
        self.lbl_musica = ctk.CTkLabel(
            info_frame,
            text="Nenhuma música",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=Cores.TEXT,
            anchor='w',
            justify='left',
            wraplength=550
        )
        self.lbl_musica.pack(anchor='w')
        
        self.lbl_artista = ctk.CTkLabel(
            info_frame,
            text="Selecione uma pasta para começar",
            font=ctk.CTkFont(size=11),
            text_color=Cores.TEXT_DIM,
            anchor='w'
        )
        self.lbl_artista.pack(anchor='w', pady=(5, 0))
        
        self.lbl_contador = ctk.CTkLabel(
            info_frame,
            text="0 / 0",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=Cores.ACCENT,
            anchor='w'
        )
        self.lbl_contador.pack(anchor='w', pady=(5, 0))
        
        # ===== BARRA DE PROGRESSO =====
        progresso_frame = ctk.CTkFrame(self, fg_color="transparent")
        progresso_frame.pack(fill='x', padx=25, pady=(10, 0))
        
        self.progresso = ctk.CTkProgressBar(
            progresso_frame,
            height=10,
            corner_radius=5,
            progress_color=Cores.ACCENT
        )
        self.progresso.pack(fill='x')
        self.progresso.set(0)
        
        # Tempos
        tempo_frame = ctk.CTkFrame(self, fg_color="transparent")
        tempo_frame.pack(fill='x', padx=25, pady=(5, 10))
        
        self.lbl_tempo_atual = ctk.CTkLabel(
            tempo_frame,
            text="0:00",
            font=ctk.CTkFont(size=11),
            text_color=Cores.TEXT_DIM
        )
        self.lbl_tempo_atual.pack(side='left')
        
        self.lbl_tempo_total = ctk.CTkLabel(
            tempo_frame,
            text="0:00",
            font=ctk.CTkFont(size=11),
            text_color=Cores.TEXT_DIM
        )
        self.lbl_tempo_total.pack(side='right')
        
        # ===== CONTROLES =====
        controles = ctk.CTkFrame(self, fg_color="transparent")
        controles.pack(pady=15)
        
        # Botão anterior
        self.btn_anterior = ctk.CTkButton(
            controles,
            text="⏮",
            width=60, height=60,
            font=ctk.CTkFont(size=26),
            fg_color=Cores.BG_LIGHT,
            hover_color=Cores.ACCENT,
            text_color=Cores.TEXT,
            corner_radius=30,
            command=self.anterior
        )
        self.btn_anterior.pack(side='left', padx=6)
        
        # Botão play/pause
        self.btn_play = ctk.CTkButton(
            controles,
            text="▶",
            width=75, height=75,
            font=ctk.CTkFont(size=32, weight="bold"),
            fg_color=Cores.ACCENT,
            hover_color=Cores.ACCENT_HOVER,
            text_color=Cores.BG_DARK,
            corner_radius=40,
            command=self.toggle_play
        )
        self.btn_play.pack(side='left', padx=10)
        
        # Botão próxima
        self.btn_proxima = ctk.CTkButton(
            controles,
            text="⏭",
            width=60, height=60,
            font=ctk.CTkFont(size=26),
            fg_color=Cores.BG_LIGHT,
            hover_color=Cores.ACCENT,
            text_color=Cores.TEXT,
            corner_radius=30,
            command=self.proxima
        )
        self.btn_proxima.pack(side='left', padx=6)
        
        # Botão aleatório
        self.btn_aleatorio = ctk.CTkButton(
            controles,
            text="🔀",
            width=60, height=60,
            font=ctk.CTkFont(size=20),
            fg_color=Cores.ACCENT if self.modo_aleatorio else Cores.BG_LIGHT,
            hover_color=Cores.ACCENT_HOVER,
            text_color=Cores.BG_DARK if self.modo_aleatorio else Cores.TEXT,
            corner_radius=30,
            command=self.toggle_aleatorio
        )
        self.btn_aleatorio.pack(side='left', padx=(25, 6))
        
        # Botão parar
        self.btn_parar = ctk.CTkButton(
            controles,
            text="⏹",
            width=60, height=60,
            font=ctk.CTkFont(size=22),
            fg_color=Cores.BG_LIGHT,
            hover_color=Cores.DANGER,
            text_color=Cores.TEXT,
            corner_radius=30,
            command=self.parar
        )
        self.btn_parar.pack(side='left', padx=6)
        
        # ===== VOLUME =====
        volume_frame = ctk.CTkFrame(self, fg_color="transparent")
        volume_frame.pack(fill='x', padx=25, pady=10)
        
        ctk.CTkLabel(
            volume_frame,
            text="🔊",
            font=ctk.CTkFont(size=18),
            text_color=Cores.TEXT
        ).pack(side='left', padx=(0, 10))
        
        self.slider_volume = ctk.CTkSlider(
            volume_frame,
            from_=0, to=100,
            width=250,
            height=20,
            progress_color=Cores.ACCENT,
            button_color=Cores.ACCENT,
            button_hover_color=Cores.ACCENT_HOVER,
            command=self.alterar_volume
        )
        self.slider_volume.set(self.volume * 100)
        self.slider_volume.pack(side='left', padx=5)
        
        self.lbl_volume = ctk.CTkLabel(
            volume_frame,
            text=f"{int(self.volume * 100)}%",
            font=ctk.CTkFont(size=12),
            text_color=Cores.TEXT,
            width=45
        )
        self.lbl_volume.pack(side='left', padx=5)
        
        # ===== BOTÕES DE AÇÃO =====
        acoes = ctk.CTkFrame(self, fg_color="transparent")
        acoes.pack(fill='x', padx=25, pady=15)
        
        self.btn_abrir = ctk.CTkButton(
            acoes,
            text="📁  Abrir Pasta",
            width=150, height=40,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=Cores.ACCENT,
            hover_color=Cores.ACCENT_HOVER,
            text_color=Cores.BG_DARK,
            corner_radius=10,
            command=self.escolher_pasta
        )
        self.btn_abrir.pack(side='left', padx=(0, 8))
        
        self.btn_playlist = ctk.CTkButton(
            acoes,
            text="📋  Ver Playlist",
            width=150, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=Cores.BG_LIGHT,
            hover_color=Cores.ACCENT,
            text_color=Cores.TEXT,
            corner_radius=10,
            command=self.mostrar_playlist
        )
        self.btn_playlist.pack(side='left', padx=8)
        
        self.btn_reorganizar = ctk.CTkButton(
            acoes,
            text="🔄  Reorganizar",
            width=150, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=Cores.BG_LIGHT,
            hover_color=Cores.ACCENT,
            text_color=Cores.TEXT,
            corner_radius=10,
            command=self.reorganizar
        )
        self.btn_reorganizar.pack(side='left', padx=8)
        
        self.btn_sobre = ctk.CTkButton(
            acoes,
            text="ℹ️  Sobre",
            width=100, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=Cores.BG_LIGHT,
            hover_color=Cores.ACCENT,
            text_color=Cores.TEXT,
            corner_radius=10,
            command=self.mostrar_sobre
        )
        self.btn_sobre.pack(side='right')
        
        # ===== STATUS BAR =====
        self.lbl_status = ctk.CTkLabel(
            self,
            text="Pronto",
            font=ctk.CTkFont(size=11),
            text_color=Cores.TEXT_DIM,
            anchor='w',
            height=30,
            fg_color=Cores.BG_MEDIUM,
            corner_radius=0
        )
        self.lbl_status.pack(fill='x', side='bottom')
    
    def carregar_pasta_anterior(self):
        """Carrega a pasta usada anteriormente"""
        if self.pasta_musicas and os.path.exists(self.pasta_musicas):
            self.atualizar_status(f"💡 Última pasta: {self.pasta_musicas}")
            self.lbl_pasta.configure(text=f"📁 {self.pasta_musicas}")
            
            resposta = ctk.CTkInputDialog(
                text=f"Carregar a última pasta?\n\n{self.pasta_musicas}",
                title="Carregar pasta"
            )
            # CustomTkinter não tem yes/no nativo, vamos carregar automaticamente
            # (você pode clicar em Abrir Pasta depois)
    
    def escolher_pasta(self):
        """Escolhe a pasta de músicas"""
        from tkinter import filedialog
        
        pasta = filedialog.askdirectory(
            title="Escolha a pasta com suas músicas",
            initialdir=self.pasta_musicas or os.path.expanduser("~")
        )
        
        if pasta:
            self.carregar_musicas(pasta)
    
    def carregar_musicas(self, pasta):
        """Carrega todas as músicas da pasta"""
        self.atualizar_status("🔍 Buscando músicas...")
        self.update()
        
        self.pasta_musicas = pasta
        self.playlist = []
        
        formatos = ('.mp3', '.wav', '.ogg', '.m4a', '.flac')
        
        try:
            for raiz, _, arquivos in os.walk(pasta):
                for arquivo in arquivos:
                    if arquivo.lower().endswith(formatos):
                        self.playlist.append(os.path.join(raiz, arquivo))
        except Exception as e:
            self.mostrar_mensagem("Erro", f"Erro ao buscar músicas:\n{e}")
            return
        
        if not self.playlist:
            self.mostrar_mensagem(
                "Nenhuma música",
                f"Nenhuma música encontrada em:\n{pasta}"
            )
            self.atualizar_status("❌ Nenhuma música encontrada")
            return
        
        # Salva original e embaralha se necessário
        self.playlist_original = self.playlist.copy()
        if self.modo_aleatorio:
            random.shuffle(self.playlist)
        
        self.indice_atual = 0
        
        self.lbl_pasta.configure(text=f"📁 {pasta}")
        self.atualizar_status(f"✅ {len(self.playlist)} músicas carregadas!")
        self.atualizar_contador()
        self.mostrar_musica_atual()
        
        # Salva configuração
        self.salvar_config()
        
        # Toca a primeira
        self.after(300, self.tocar)
    
    def obter_duracao(self, caminho):
        """Obtém a duração da música em segundos"""
        if not MUTAGEN_OK:
            return 0
        
        try:
            ext = os.path.splitext(caminho)[1].lower()
            
            if ext == '.mp3':
                audio = MP3(caminho)
            elif ext == '.wav':
                audio = WAVE(caminho)
            elif ext == '.flac':
                audio = FLAC(caminho)
            elif ext == '.ogg':
                audio = OggVorbis(caminho)
            elif ext in ('.m4a', '.mp4'):
                audio = MP4(caminho)
            else:
                return 0
            
            return int(audio.info.length)
        except Exception:
            return 0
    
    def formatar_tempo(self, segundos):
        """Formata segundos em MM:SS"""
        if segundos < 0:
            segundos = 0
        minutos = int(segundos // 60)
        seg = int(segundos % 60)
        return f"{minutos}:{seg:02d}"
    
    def atualizar_status(self, mensagem):
        """Atualiza barra de status"""
        self.lbl_status.configure(text=mensagem)
        self.update_idletasks()
    
    def atualizar_contador(self):
        """Atualiza contador de músicas"""
        if self.playlist:
            self.lbl_contador.configure(
                text=f"🎵 {self.indice_atual + 1} / {len(self.playlist)}"
            )
        else:
            self.lbl_contador.configure(text="0 / 0")
    
    def mostrar_musica_atual(self):
        """Atualiza as informações da música atual"""
        if not self.playlist:
            return
        
        musica = self.playlist[self.indice_atual]
        nome = os.path.splitext(os.path.basename(musica))[0]
        pasta_nome = os.path.basename(os.path.dirname(musica))
        
        if len(nome) > 55:
            nome = nome[:52] + "..."
        
        self.lbl_musica.configure(text=nome)
        self.lbl_artista.configure(text=f"📁 {pasta_nome}")
        self.atualizar_contador()
        
        # Obtém duração
        self.duracao_atual = self.obter_duracao(musica)
        self.lbl_tempo_total.configure(text=self.formatar_tempo(self.duracao_atual))
        self.lbl_tempo_atual.configure(text="0:00")
        self.progresso.set(0)
    
    def tocar(self):
        """Toca a música atual"""
        if not self.playlist:
            self.escolher_pasta()
            return
        
        musica = self.playlist[self.indice_atual]
        nome = os.path.basename(musica)
        
        self._parar_player_anterior()
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.load(musica)
                pygame.mixer.music.set_volume(self.volume)
                pygame.mixer.music.play()
                
                self.tocando = True
                self.pausado = False
                self.btn_play.configure(text="⏸")
                self.atualizar_status(f"▶ Tocando: {nome}")
                self.mostrar_musica_atual()
                
                # Atualiza duração
                self.duracao_atual = self.obter_duracao(musica)
                self.lbl_tempo_total.configure(text=self.formatar_tempo(self.duracao_atual))
                
            except Exception as e:
                self.atualizar_status(f"❌ Erro: {e}")
                self.after(1500, self.proxima)
        else:
            # Modo sem pygame
            try:
                if sys.platform == "win32":
                    os.startfile(musica)
                elif sys.platform == "darwin":
                    subprocess.Popen(["afplay", musica])
                else:
                    subprocess.Popen(["xdg-open", musica], 
                                   stdout=subprocess.DEVNULL, 
                                   stderr=subprocess.DEVNULL)
                
                self.tocando = True
                self.pausado = False
                self.btn_play.configure(text="⏸")
                self.atualizar_status(f"▶ Tocando: {nome}")
                self.mostrar_musica_atual()
                
            except Exception as e:
                self.atualizar_status(f"❌ Erro: {e}")
    
    def _parar_player_anterior(self):
        """Para players externos (Windows)"""
        if sys.platform == "win32":
            try:
                for proc in ['wmplayer.exe', 'Music.UI.exe', 'Groove.exe']:
                    subprocess.run(
                        ['taskkill', '/F', '/IM', proc],
                        capture_output=True, shell=True
                    )
            except:
                pass
    
    def toggle_play(self):
        """Play/Pausa"""
        if not self.playlist:
            self.escolher_pasta()
            return
        
        if not self.tocando:
            self.tocar()
        elif self.pausado:
            if PYGAME_OK:
                pygame.mixer.music.unpause()
            self.pausado = False
            self.btn_play.configure(text="⏸")
            self.atualizar_status("▶ Retomado")
        else:
            if PYGAME_OK:
                pygame.mixer.music.pause()
            self.pausado = True
            self.btn_play.configure(text="▶")
            self.atualizar_status("⏸ Pausado")
    
    def parar(self):
        """Para a música"""
        if PYGAME_OK:
            try:
                pygame.mixer.music.stop()
            except:
                pass
        
        self._parar_player_anterior()
        
        self.tocando = False
        self.pausado = False
        self.btn_play.configure(text="▶")
        self.progresso.set(0)
        self.lbl_tempo_atual.configure(text="0:00")
        self.atualizar_status("⏹ Parado")
    
    def proxima(self):
        """Próxima música"""
        if not self.playlist:
            return
        
        self._parar_player_anterior()
        self.indice_atual = (self.indice_atual + 1) % len(self.playlist)
        self.tocar()
    
    def anterior(self):
        """Música anterior"""
        if not self.playlist:
            return
        
        self._parar_player_anterior()
        self.indice_atual = (self.indice_atual - 1) % len(self.playlist)
        self.tocar()
    
    def toggle_aleatorio(self):
        """Ativa/desativa modo aleatório"""
        self.modo_aleatorio = not self.modo_aleatorio
        
        if self.modo_aleatorio:
            self.btn_aleatorio.configure(
                fg_color=Cores.ACCENT,
                text_color=Cores.BG_DARK
            )
            self.atualizar_status("🔀 Modo aleatório ativado")
        else:
            self.btn_aleatorio.configure(
                fg_color=Cores.BG_LIGHT,
                text_color=Cores.TEXT
            )
            self.atualizar_status("➡ Modo sequencial ativado")
        
        self.salvar_config()
    
    def reorganizar(self):
        """Reorganiza a playlist"""
        if not self.playlist:
            return
        
        musica_atual = self.playlist[self.indice_atual]
        random.shuffle(self.playlist)
        
        if musica_atual in self.playlist:
            idx = self.playlist.index(musica_atual)
            self.playlist.pop(idx)
            self.playlist.insert(0, musica_atual)
            self.indice_atual = 0
        
        self.atualizar_status("🔀 Playlist reorganizada!")
        self.mostrar_musica_atual()
    
    def alterar_volume(self, valor):
        """Altera o volume"""
        self.volume = int(valor) / 100
        self.lbl_volume.configure(text=f"{int(valor)}%")
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.set_volume(self.volume)
            except:
                pass
    
    def monitorar_progresso(self):
        """Thread que monitora o progresso da música"""
        while self.rodando:
            try:
                if PYGAME_OK and self.tocando and not self.pausado:
                    if not pygame.mixer.music.get_busy():
                        # Música terminou
                        self.after(0, self.proxima)
                    else:
                        # Atualiza barra de progresso
                        pos_ms = pygame.mixer.music.get_pos()
                        if pos_ms >= 0:
                            pos_seg = pos_ms / 1000
                            self.after(0, lambda p=pos_seg: self.atualizar_barra_progresso(p))
                time.sleep(0.3)
            except Exception:
                time.sleep(1)
    
    def atualizar_barra_progresso(self, posicao):
        """Atualiza a barra de progresso"""
        try:
            self.lbl_tempo_atual.configure(text=self.formatar_tempo(posicao))
            
            if self.duracao_atual > 0:
                progresso = min(1.0, posicao / self.duracao_atual)
                self.progresso.set(progresso)
        except:
            pass
    
    def mostrar_playlist(self):
        """Mostra a playlist em janela"""
        if not self.playlist:
            self.mostrar_mensagem("Playlist", "Nenhuma música carregada")
            return
        
        janela = ctk.CTkToplevel(self)
        janela.title(f"📋 Playlist - {len(self.playlist)} músicas")
        janela.geometry("650x600")
        janela.transient(self)
        
        ctk.CTkLabel(
            janela,
            text=f"📋  Playlist ({len(self.playlist)} músicas)",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=Cores.TEXT
        ).pack(pady=15)
        
        # Frame com scroll
        frame_scroll = ctk.CTkScrollableFrame(
            janela,
            fg_color=Cores.BG_MEDIUM,
            corner_radius=10
        )
        frame_scroll.pack(fill='both', expand=True, padx=15, pady=10)
        
        # Lista de músicas como botões
        for i, musica in enumerate(self.playlist):
            nome = os.path.basename(musica)
            if len(nome) > 70:
                nome = nome[:67] + "..."
            
            if i == self.indice_atual:
                cor = Cores.ACCENT
                texto_cor = Cores.BG_DARK
                prefixo = "▶ "
                fonte = ctk.CTkFont(size=12, weight="bold")
            else:
                cor = "transparent"
                texto_cor = Cores.TEXT
                prefixo = "   "
                fonte = ctk.CTkFont(size=11)
            
            btn = ctk.CTkButton(
                frame_scroll,
                text=f"{prefixo}{i+1}. {nome}",
                font=fonte,
                fg_color=cor,
                text_color=texto_cor,
                hover_color=Cores.BG_LIGHT,
                anchor='w',
                height=32,
                corner_radius=6,
                command=lambda idx=i: self.tocar_da_playlist(idx, janela)
            )
            btn.pack(fill='x', pady=1, padx=5)
        
        # Botão fechar
        ctk.CTkButton(
            janela,
            text="Fechar",
            width=120, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=Cores.ACCENT,
            hover_color=Cores.ACCENT_HOVER,
            text_color=Cores.BG_DARK,
            corner_radius=10,
            command=janela.destroy
        ).pack(pady=15)
    
    def tocar_da_playlist(self, indice, janela):
        """Toca uma música específica da playlist"""
        self._parar_player_anterior()
        self.indice_atual = indice
        self.tocar()
        janela.destroy()
    
    def mostrar_sobre(self):
        """Mostra informações sobre o programa"""
        sobre_janela = ctk.CTkToplevel(self)
        sobre_janela.title("ℹ️  Sobre")
        sobre_janela.geometry("500x500")
        sobre_janela.transient(self)
        
        # Ícone grande
        ctk.CTkLabel(
            sobre_janela,
            text="🎵",
            font=ctk.CTkFont(size=80),
            text_color=Cores.ACCENT
        ).pack(pady=(30, 10))
        
        ctk.CTkLabel(
            sobre_janela,
            text="Player de Música para Estudos",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=Cores.TEXT
        ).pack()
        
        ctk.CTkLabel(
            sobre_janela,
            text="Versão 4.0 - CustomTkinter",
            font=ctk.CTkFont(size=12),
            text_color=Cores.TEXT_DIM
        ).pack(pady=(5, 20))
        
        # Modo
        modo_pygame = "✅ Pygame (completo)" if PYGAME_OK else "⚠️  Modo compatibilidade"
        modo_mutagen = "✅ Mutagen (progresso real)" if MUTAGEN_OK else "⚠️  Sem duração"
        
        info = f"""
Recursos:
• Interface moderna com CustomTkinter
• Reprodução aleatória de músicas
• Barra de progresso real
• Suporte a MP3, WAV, OGG, M4A, FLAC
• Compatível com Windows e Linux

Status:
• {modo_pygame}
• {modo_mutagen}

Atalhos:
• Espaço: Play/Pausa
• ← →: Anterior/Próxima
• Ctrl+O: Abrir pasta
• Esc: Sair

📚 Bons estudos! 🎶
        """
        
        ctk.CTkLabel(
            sobre_janela,
            text=info,
            font=ctk.CTkFont(size=12),
            text_color=Cores.TEXT,
            justify='left'
        ).pack(pady=10, padx=30)
        
        ctk.CTkButton(
            sobre_janela,
            text="Fechar",
            width=120, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=Cores.ACCENT,
            hover_color=Cores.ACCENT_HOVER,
            text_color=Cores.BG_DARK,
            corner_radius=10,
            command=sobre_janela.destroy
        ).pack(pady=20)
    
    def mostrar_mensagem(self, titulo, mensagem):
        """Mostra uma mensagem (usa messagebox padrão)"""
        from tkinter import messagebox
        messagebox.showinfo(titulo, mensagem)
    
    def ao_fechar(self):
        """Fecha o programa"""
        self.rodando = False
        self.salvar_config()
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.stop()
                pygame.quit()
            except:
                pass
        
        self._parar_player_anterior()
        self.destroy()

def main():
    try:
        app = PlayerModerno()
        app.mainloop()
    except Exception as e:
        print(f"Erro ao iniciar: {e}")
        import traceback
        traceback.print_exc()
        input("Pressione Enter para sair...")

if __name__ == "__main__":
    main()