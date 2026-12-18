"""
PLAYER DE MÚSICA COM INTERFACE GRÁFICA
Funciona SEM pygame - usa player do sistema
Compatível com Windows e Linux
"""
import os
import random
import sys
import subprocess
import threading
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Tenta importar pygame (opcional)
try:
    import pygame
    pygame.mixer.init()
    PYGAME_OK = True
except (ImportError, Exception):
    PYGAME_OK = False

class Theme:
    BG_DARK = "#1e1e2e"
    BG_MEDIUM = "#282838"
    BG_LIGHT = "#313145"
    ACCENT = "#89b4fa"
    ACCENT_HOVER = "#74a8f0"
    TEXT = "#cdd6f4"
    TEXT_DIM = "#7f849c"
    SUCCESS = "#a6e3a1"
    DANGER = "#f38ba8"

class MusicPlayerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🎵 Player de Música para Estudos")
        self.root.geometry("850x650")
        self.root.minsize(750, 550)
        self.root.configure(bg=Theme.BG_DARK)
        
        # Variáveis
        self.playlist = []
        self.indice_atual = 0
        self.tocando = False
        self.pausado = False
        self.volume = 0.7
        self.pasta_musicas = ""
        self.rodando = True
        self.modo_aleatorio = True
        self.processo_player = None  # Para controle do player externo
        
        # Configura estilo
        self.configurar_estilo()
        
        # Cria interface
        self.criar_interface()
        
        # Configura fechamento
        self.root.protocol("WM_DELETE_WINDOW", self.ao_fechar)
        
        # Status inicial
        if PYGAME_OK:
            self.atualizar_status("✅ Pygame carregado - Controle total disponível")
        else:
            self.atualizar_status("ℹ️ Modo compatibilidade - usando player do sistema")
        
        # Tenta carregar pasta padrão
        self.root.after(500, self.carregar_pasta_padrao)
        
        # Atualiza interface periodicamente
        self.root.after(1000, self.atualizar_loop)
    
    def configurar_estilo(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        style.configure('Modern.Horizontal.TProgressbar',
                       background=Theme.ACCENT,
                       troughcolor=Theme.BG_LIGHT,
                       borderwidth=0,
                       lightcolor=Theme.ACCENT,
                       darkcolor=Theme.ACCENT)
    
    def criar_interface(self):
        # ===== CABEÇALHO =====
        header = tk.Frame(self.root, bg=Theme.BG_MEDIUM, height=85)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        tk.Label(
            header,
            text="🎵 Player de Música para Estudos",
            font=('Segoe UI', 16, 'bold'),
            bg=Theme.BG_MEDIUM,
            fg=Theme.TEXT
        ).pack(pady=(15, 0))
        
        self.lbl_pasta = tk.Label(
            header,
            text="Nenhuma pasta selecionada",
            font=('Segoe UI', 9),
            bg=Theme.BG_MEDIUM,
            fg=Theme.TEXT_DIM
        )
        self.lbl_pasta.pack()
        
        # ===== CARD DA MÚSICA ATUAL =====
        card = tk.Frame(self.root, bg=Theme.BG_MEDIUM, bd=0)
        card.pack(fill='x', padx=30, pady=20)
        
        # Ícone musical grande
        icone_frame = tk.Frame(card, bg=Theme.BG_LIGHT, width=100, height=100)
        icone_frame.pack(side='left', padx=20, pady=20)
        icone_frame.pack_propagate(False)
        
        self.lbl_icone = tk.Label(
            icone_frame,
            text="🎵",
            font=('Segoe UI', 40),
            bg=Theme.BG_LIGHT,
            fg=Theme.ACCENT
        )
        self.lbl_icone.pack(expand=True)
        
        # Info
        info_frame = tk.Frame(card, bg=Theme.BG_MEDIUM)
        info_frame.pack(side='left', fill='both', expand=True, padx=10, pady=20)
        
        self.lbl_musica = tk.Label(
            info_frame,
            text="Nenhuma música",
            font=('Segoe UI', 15, 'bold'),
            bg=Theme.BG_MEDIUM,
            fg=Theme.TEXT,
            anchor='w',
            wraplength=550,
            justify='left'
        )
        self.lbl_musica.pack(anchor='w')
        
        self.lbl_artista = tk.Label(
            info_frame,
            text="Selecione uma pasta para começar",
            font=('Segoe UI', 10),
            bg=Theme.BG_MEDIUM,
            fg=Theme.TEXT_DIM,
            anchor='w'
        )
        self.lbl_artista.pack(anchor='w', pady=(5, 0))
        
        self.lbl_contador = tk.Label(
            info_frame,
            text="0 / 0",
            font=('Segoe UI', 10, 'bold'),
            bg=Theme.BG_MEDIUM,
            fg=Theme.ACCENT,
            anchor='w'
        )
        self.lbl_contador.pack(anchor='w', pady=(5, 0))
        
        # ===== BARRA DE PROGRESSO (fake, só visual) =====
        self.progresso = ttk.Progressbar(
            self.root,
            style='Modern.Horizontal.TProgressbar',
            mode='indeterminate',
            length=400
        )
        self.progresso.pack(fill='x', padx=30, pady=(0, 5))
        
        # ===== CONTROLES =====
        controles = tk.Frame(self.root, bg=Theme.BG_DARK)
        controles.pack(pady=15)
        
        # Função auxiliar para criar botões bonitos
        def criar_botao(parent, texto, comando, bg=Theme.BG_LIGHT, fg=Theme.TEXT, 
                       fonte=('Segoe UI', 16), width=4, height=1, padx=5):
            btn = tk.Button(
                parent,
                text=texto,
                font=fonte,
                bg=bg,
                fg=fg,
                bd=0,
                width=width,
                height=height,
                cursor='hand2',
                activebackground=Theme.ACCENT,
                activeforeground=Theme.BG_DARK,
                command=comando,
                relief='flat'
            )
            btn.pack(side='left', padx=padx)
            return btn
        
        self.btn_anterior = criar_botao(
            controles, "⏮", self.anterior,
            fonte=('Segoe UI', 20)
        )
        
        self.btn_play = criar_botao(
            controles, "▶", self.toggle_play,
            bg=Theme.ACCENT, fg=Theme.BG_DARK,
            fonte=('Segoe UI', 22, 'bold'),
            width=4, height=1, padx=10
        )
        
        self.btn_proxima = criar_botao(
            controles, "⏭", self.proxima,
            fonte=('Segoe UI', 20)
        )
        
        self.btn_aleatorio = criar_botao(
            controles, "🔀", self.toggle_aleatorio,
            bg=Theme.ACCENT, fg=Theme.BG_DARK,
            fonte=('Segoe UI', 14),
            width=4, height=2, padx=(20, 5)
        )
        
        self.btn_parar = criar_botao(
            controles, "⏹", self.parar,
            fonte=('Segoe UI', 14),
            width=4, height=2
        )
        
        # ===== VOLUME =====
        frame_volume = tk.Frame(self.root, bg=Theme.BG_DARK)
        frame_volume.pack(fill='x', padx=30, pady=10)
        
        tk.Label(
            frame_volume, text="🔊",
            font=('Segoe UI', 14),
            bg=Theme.BG_DARK, fg=Theme.TEXT
        ).pack(side='left', padx=(0, 5))
        
        self.slider_volume = tk.Scale(
            frame_volume,
            from_=0, to=100,
            orient='horizontal',
            bg=Theme.BG_DARK,
            fg=Theme.TEXT,
            troughcolor=Theme.BG_LIGHT,
            activebackground=Theme.ACCENT,
            highlightthickness=0,
            bd=0,
            length=250,
            showvalue=False,
            command=self.alterar_volume
        )
        self.slider_volume.set(70)
        self.slider_volume.pack(side='left', padx=10)
        
        self.lbl_volume = tk.Label(
            frame_volume, text="70%",
            font=('Segoe UI', 10),
            bg=Theme.BG_DARK, fg=Theme.TEXT,
            width=5
        )
        self.lbl_volume.pack(side='left')
        
        # Aviso se não tem pygame
        if not PYGAME_OK:
            aviso = tk.Label(
                frame_volume,
                text="⚠️ Volume/Pausa requerem pygame",
                font=('Segoe UI', 9),
                bg=Theme.BG_DARK, fg=Theme.TEXT_DIM
            )
            aviso.pack(side='right')
        
        # ===== BOTÕES DE AÇÃO =====
        acoes = tk.Frame(self.root, bg=Theme.BG_DARK)
        acoes.pack(fill='x', padx=30, pady=10)
        
        def criar_botao_acao(parent, texto, comando, cor=Theme.BG_LIGHT):
            btn = tk.Button(
                parent,
                text=texto,
                font=('Segoe UI', 10),
                bg=cor,
                fg=Theme.TEXT,
                bd=0,
                padx=15,
                pady=8,
                cursor='hand2',
                activebackground=Theme.ACCENT,
                activeforeground=Theme.BG_DARK,
                command=comando,
                relief='flat'
            )
            btn.pack(side='left', padx=5)
            return btn
        
        criar_botao_acao(acoes, "📁 Abrir Pasta", self.escolher_pasta, Theme.ACCENT)
        criar_botao_acao(acoes, "📋 Ver Playlist", self.mostrar_playlist)
        criar_botao_acao(acoes, "🔄 Reorganizar", self.reorganizar)
        criar_botao_acao(acoes, "ℹ️ Sobre", self.mostrar_sobre)
        
        # ===== STATUS BAR =====
        self.lbl_status = tk.Label(
            self.root,
            text="Pronto",
            font=('Segoe UI', 9),
            bg=Theme.BG_MEDIUM,
            fg=Theme.TEXT_DIM,
            anchor='w',
            padx=15,
            pady=8
        )
        self.lbl_status.pack(fill='x', side='bottom')
        
        # ===== ATALHOS =====
        self.root.bind('<space>', lambda e: self.toggle_play())
        self.root.bind('<Right>', lambda e: self.proxima())
        self.root.bind('<Left>', lambda e: self.anterior())
        self.root.bind('<Control-o>', lambda e: self.escolher_pasta())
        self.root.bind('<Escape>', lambda e: self.ao_fechar())
    
    def carregar_pasta_padrao(self):
        """Tenta carregar pasta de músicas padrão"""
        pastas = [
            os.path.join(os.path.expanduser("~"), "Music"),
            os.path.join(os.path.expanduser("~"), "Música"),
            "D:\\Musicas",
            "D:\\Music",
            "E:\\Musicas",
        ]
        
        for pasta in pastas:
            if os.path.exists(pasta):
                # Verifica se tem músicas
                tem = False
                for _ in Path(pasta).rglob("*.mp3"):
                    tem = True
                    break
                if not tem:
                    for _ in Path(pasta).rglob("*.wav"):
                        tem = True
                        break
                
                if tem:
                    self.atualizar_status(f"💡 Pasta encontrada: {pasta} (clique em Abrir Pasta)")
                    return
    
    def escolher_pasta(self):
        """Diálogo para escolher pasta"""
        pasta = filedialog.askdirectory(
            title="Escolha a pasta com suas músicas",
            initialdir=self.pasta_musicas or os.path.expanduser("~")
        )
        
        if pasta:
            self.carregar_musicas(pasta)
    
    def carregar_musicas(self, pasta):
        """Carrega todas as músicas da pasta"""
        self.atualizar_status("🔍 Buscando músicas...")
        self.root.update()
        
        self.pasta_musicas = pasta
        self.playlist = []
        
        formatos = ('.mp3', '.wav', '.ogg', '.m4a', '.flac')
        
        try:
            for raiz, _, arquivos in os.walk(pasta):
                for arquivo in arquivos:
                    if arquivo.lower().endswith(formatos):
                        self.playlist.append(os.path.join(raiz, arquivo))
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao buscar músicas:\n{e}")
            return
        
        if not self.playlist:
            messagebox.showwarning(
                "Nenhuma música",
                f"Nenhuma música encontrada em:\n{pasta}\n\n"
                "Formatos suportados: MP3, WAV, OGG, M4A, FLAC"
            )
            self.atualizar_status("❌ Nenhuma música encontrada")
            return
        
        # Embaralha se modo aleatório
        if self.modo_aleatorio:
            random.shuffle(self.playlist)
        
        self.indice_atual = 0
        
        self.lbl_pasta.config(text=f"📁 {pasta}")
        self.atualizar_status(f"✅ {len(self.playlist)} músicas carregadas!")
        self.atualizar_contador()
        self.mostrar_musica_atual()
        
        # Pergunta se quer tocar
        self.root.after(200, self.tocar)
    
    def atualizar_status(self, mensagem):
        self.lbl_status.config(text=mensagem)
        self.root.update_idletasks()
    
    def atualizar_contador(self):
        if self.playlist:
            self.lbl_contador.config(
                text=f"🎵 {self.indice_atual + 1} / {len(self.playlist)}"
            )
        else:
            self.lbl_contador.config(text="0 / 0")
    
    def atualizar_loop(self):
        """Loop de atualização (para verificar se música externa parou)"""
        if not self.rodando:
            return
        
        # Se estiver tocando sem pygame, verifica se o processo ainda está ativo
        if not PYGAME_OK and self.tocando and not self.pausado:
            # Não conseguimos detectar facilmente o fim da música
            # então deixamos o usuário controlar
            pass
        
        self.root.after(1000, self.atualizar_loop)
    
    def mostrar_musica_atual(self):
        """Atualiza informações da música"""
        if not self.playlist:
            return
        
        musica = self.playlist[self.indice_atual]
        nome = os.path.splitext(os.path.basename(musica))[0]
        pasta_nome = os.path.basename(os.path.dirname(musica))
        
        # Limita tamanho
        if len(nome) > 60:
            nome = nome[:57] + "..."
        
        self.lbl_musica.config(text=nome)
        self.lbl_artista.config(text=f"📁 {pasta_nome}")
        self.atualizar_contador()
    
    def tocar(self):
        """Toca música atual"""
        if not self.playlist:
            self.escolher_pasta()
            return
        
        musica = self.playlist[self.indice_atual]
        nome = os.path.basename(musica)
        
        # Para player anterior
        self._parar_player_anterior()
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.load(musica)
                pygame.mixer.music.set_volume(self.volume)
                pygame.mixer.music.play()
                self.tocando = True
                self.pausado = False
                self.btn_play.config(text="⏸")
                self.atualizar_status(f"▶ Tocando: {nome}")
                self.mostrar_musica_atual()
                self.progresso.start(10)
            except Exception as e:
                self.atualizar_status(f"❌ Erro: {e}")
                self.root.after(1500, self.proxima)
        else:
            # Modo sem pygame - usa player do sistema
            try:
                if sys.platform == "win32":
                    # Windows - abre com player padrão
                    os.startfile(musica)
                elif sys.platform == "darwin":
                    # macOS
                    self.processo_player = subprocess.Popen(["afplay", musica])
                else:
                    # Linux
                    self.processo_player = subprocess.Popen(
                        ["xdg-open", musica],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                
                self.tocando = True
                self.pausado = False
                self.btn_play.config(text="⏸")
                self.atualizar_status(f"▶ Tocando: {nome}")
                self.mostrar_musica_atual()
                self.progresso.start(10)
                
            except Exception as e:
                self.atualizar_status(f"❌ Erro: {e}")
                messagebox.showerror("Erro", f"Não foi possível tocar:\n{e}")
    
    def _parar_player_anterior(self):
        """Para o player externo anterior (Windows)"""
        if sys.platform == "win32":
            try:
                subprocess.run(
                    ['taskkill', '/F', '/IM', 'wmplayer.exe'],
                    capture_output=True, shell=True
                )
                subprocess.run(
                    ['taskkill', '/F', '/IM', 'Music.UI.exe'],
                    capture_output=True, shell=True
                )
                subprocess.run(
                    ['taskkill', '/F', '/IM', 'Groove.exe'],
                    capture_output=True, shell=True
                )
            except:
                pass
        elif self.processo_player:
            try:
                self.processo_player.terminate()
                self.processo_player = None
            except:
                pass
    
    # @CodeScene(disable:"Bumpy Road Ahead")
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
            self.btn_play.config(text="⏸")
            self.atualizar_status("▶ Retomado")
            self.progresso.start(10)
        else:
            if PYGAME_OK:
                pygame.mixer.music.pause()
                self.pausado = True
                self.btn_play.config(text="▶")
                self.atualizar_status("⏸ Pausado")
                self.progresso.stop()
            else:
                # Sem pygame, pausa = parar
                self.parar()
                self.atualizar_status("⏸ Pausa não suportada sem pygame - use Play para retomar")
    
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
        self.btn_play.config(text="▶")
        self.progresso.stop()
        self.progresso['value'] = 0
        self.atualizar_status("⏹ Parado")
    
    def proxima(self):
        """Próxima música"""
        if not self.playlist:
            return
        
        self._parar_player_anterior()
        time.sleep(0.2)
        
        self.indice_atual = (self.indice_atual + 1) % len(self.playlist)
        self.tocar()
    
    def anterior(self):
        """Música anterior"""
        if not self.playlist:
            return
        
        self._parar_player_anterior()
        time.sleep(0.2)
        
        self.indice_atual = (self.indice_atual - 1) % len(self.playlist)
        self.tocar()
    
    def toggle_aleatorio(self):
        """Ativa/desativa modo aleatório"""
        self.modo_aleatorio = not self.modo_aleatorio
        
        if self.modo_aleatorio:
            self.btn_aleatorio.config(bg=Theme.ACCENT, fg=Theme.BG_DARK)
            self.atualizar_status("🔀 Modo aleatório ativado")
        else:
            self.btn_aleatorio.config(bg=Theme.BG_LIGHT, fg=Theme.TEXT)
            self.atualizar_status("➡ Modo sequencial ativado")
    
    def reorganizar(self):
        """Reorganiza a playlist"""
        if not self.playlist:
            return
        
        musica_atual = self.playlist[self.indice_atual]
        random.shuffle(self.playlist)
        
        # Mantém a música atual na primeira posição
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
        self.lbl_volume.config(text=f"{int(valor)}%")
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.set_volume(self.volume)
            except:
                pass
    
    def mostrar_playlist(self):
        """Janela com lista de músicas"""
        if not self.playlist:
            messagebox.showinfo("Playlist", "Nenhuma música carregada")
            return
        
        janela = tk.Toplevel(self.root)
        janela.title(f"📋 Playlist - {len(self.playlist)} músicas")
        janela.geometry("650x550")
        janela.configure(bg=Theme.BG_DARK)
        janela.transient(self.root)
        
        tk.Label(
            janela,
            text=f"📋 Playlist ({len(self.playlist)} músicas)",
            font=('Segoe UI', 14, 'bold'),
            bg=Theme.BG_DARK,
            fg=Theme.TEXT
        ).pack(pady=15)
        
        frame_scroll = tk.Frame(janela, bg=Theme.BG_DARK)
        frame_scroll.pack(fill='both', expand=True, padx=15, pady=10)
        
        scrollbar = tk.Scrollbar(frame_scroll)
        scrollbar.pack(side='right', fill='y')
        
        lista = tk.Listbox(
            frame_scroll,
            bg=Theme.BG_MEDIUM,
            fg=Theme.TEXT,
            selectbackground=Theme.ACCENT,
            selectforeground=Theme.BG_DARK,
            font=('Segoe UI', 10),
            bd=0,
            highlightthickness=0,
            yscrollcommand=scrollbar.set,
            activestyle='none'
        )
        lista.pack(fill='both', expand=True)
        scrollbar.config(command=lista.yview)
        
        for i, musica in enumerate(self.playlist):
            nome = os.path.basename(musica)
            if len(nome) > 70:
                nome = nome[:67] + "..."
            
            prefixo = "▶ " if i == self.indice_atual else "   "
            lista.insert('end', f"{prefixo}{i+1}. {nome}")
            
            if i == self.indice_atual:
                lista.itemconfig(i, bg=Theme.BG_LIGHT)
        
        lista.see(self.indice_atual)
        
        def duplo_clique(event):
            sel = lista.curselection()
            if sel:
                self._parar_player_anterior()
                self.indice_atual = sel[0]
                self.tocar()
                janela.destroy()
        
        lista.bind('<Double-Button-1>', duplo_clique)
        
        tk.Button(
            janela,
            text="Fechar",
            font=('Segoe UI', 10),
            bg=Theme.ACCENT,
            fg=Theme.BG_DARK,
            bd=0,
            padx=30,
            pady=8,
            cursor='hand2',
            activebackground=Theme.ACCENT_HOVER,
            command=janela.destroy
        ).pack(pady=15)
    
    def mostrar_sobre(self):
        """Sobre o programa"""
        modo = "🎮 Pygame (completo)" if PYGAME_OK else "🖥️ Player do Sistema"
        
        sobre = f"""
🎵 Player de Música para Estudos

Versão: 3.0 (GUI)
Modo de reprodução: {modo}

Recursos:
• Reprodução aleatória de músicas
• Interface moderna e intuitiva
• Suporte a MP3, WAV, OGG, M4A, FLAC
• Compatível com Windows e Linux

Atalhos de teclado:
• Espaço: Play/Pausa
• ← →: Anterior/Próxima
• Ctrl+O: Abrir pasta
• Esc: Sair

{"⚠️ Instale pygame para controle total:" if not PYGAME_OK else "✅ Todos os recursos disponíveis!"}
{"   pip install pygame" if not PYGAME_OK else ""}

📚 Bons estudos! 🎶
"""
        messagebox.showinfo("Sobre", sobre)
    
    def ao_fechar(self):
        """Fecha o programa"""
        self.rodando = False
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.stop()
                pygame.quit()
            except:
                pass
        
        self._parar_player_anterior()
        self.root.destroy()

def main():
    root = tk.Tk()
    
    # Tenta ícone
    try:
        if os.path.exists('music.ico'):
            root.iconbitmap('music.ico')
    except:
        pass
    
    app = MusicPlayerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()