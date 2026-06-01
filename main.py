"""
Interface graphique principale (GUI) — Bibliothèque Intelligente.
Thème esthétique : Premium Slate Dark avec accents Indigo.
Gère l'interface Tkinter, le CRUD des livres et l'interaction avec le Chatbot IA.
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from db import Database
from models import Book
from chatbot import initialize_chatbot

# ── Palette de couleurs (Slate Dark Theme) ───────────────────────────────────
BG_ROOT   = "#0a0f1e"   # Fond principal très sombre (navy)
BG_HEADER = "#111827"   # En-tête
BG_CARD   = "#1e2a3a"   # Cartes / cadres
BG_FIELD  = "#253045"   # Champs de saisie
BG_LIST   = "#141d2e"   # Liste des livres
FG_LIGHT  = "#f0f4ff"   # Texte principal
FG_GRAY   = "#7b8db0"   # Texte secondaire
FG_ACCENT = "#6c63ff"   # Indigo / Violet accent
FG_GREEN  = "#10d9a0"   # Teal / succès
FG_RED    = "#ff4f6d"   # Rouge / danger
FG_GOLD   = "#fbbf24"   # Or / avertissement
BORDER    = "#2e3d55"   # Bordures des widgets


class LibraryGUI:
    """Interface graphique principale de la bibliothèque."""

    def __init__(self, root: tk.Tk):
        """
        Initialise la fenêtre Tkinter, la base de données, le chatbot et l'interface.
        
        Args:
            root (tk.Tk): Fenêtre racine Tkinter.
        """
        self.root = root
        self.root.title("📚  Bibliothèque Intelligente")
        self.root.geometry("1200x820")
        self.root.minsize(900, 650)
        self.root.configure(bg=BG_ROOT)

        # Connexion à la base de données locale
        self.db = Database("library.db")
        # Connexion et initialisation du modèle IA local d'Ollama
        self.chatbot = initialize_chatbot(self.db)

        # Configuration des styles graphiques et construction de l'interface
        self._setup_styles()
        self._build_ui()
        # Chargement de la liste des livres depuis la base de données
        self._populate_book_list()

    # ── Styles graphiques TTK ────────────────────────────────────────────────
    def _setup_styles(self):
        """Configure les polices, couleurs et thèmes pour l'ensemble des widgets TTK."""
        s = ttk.Style()
        s.theme_use("clam")  # Thème clam pour permettre la personnalisation des couleurs

        s.configure(".", background=BG_CARD, foreground=FG_LIGHT,
                    font=("Segoe UI", 10), borderwidth=0)

        # Style de l'onglet (Notebook)
        s.configure("TNotebook", background=BG_ROOT, borderwidth=0)
        s.configure("TNotebook.Tab", background=BG_CARD, foreground=FG_GRAY,
                    padding=[22, 11], font=("Segoe UI", 10, "bold"))
        s.map("TNotebook.Tab",
              background=[("selected", FG_ACCENT), ("active", "#4f46e5")],
              foreground=[("selected", FG_LIGHT), ("active", FG_LIGHT)])

        # Conteneurs (Frames)
        s.configure("TFrame", background=BG_CARD)
        s.configure("Root.TFrame", background=BG_ROOT)

        # Cadres à titre (LabelFrame)
        s.configure("TLabelframe", background=BG_CARD, bordercolor=BORDER,
                    borderwidth=1, relief="solid", padding=14)
        s.configure("TLabelframe.Label", background=BG_CARD,
                    foreground=FG_ACCENT, font=("Segoe UI", 10, "bold"))

        # Libellés (Labels)
        s.configure("TLabel", background=BG_CARD, foreground=FG_LIGHT,
                    font=("Segoe UI", 10))
        s.configure("Sub.TLabel", background=BG_CARD, foreground=FG_GRAY,
                    font=("Segoe UI", 9))

        # Listes déroulantes (Combobox)
        s.configure("TCombobox", fieldbackground=BG_FIELD, foreground=FG_LIGHT,
                    arrowcolor=FG_LIGHT, borderwidth=0)
        s.map("TCombobox", fieldbackground=[("readonly", BG_FIELD)],
              foreground=[("readonly", FG_LIGHT)])

        # Barre de défilement (Scrollbar)
        s.configure("TScrollbar", background=BG_CARD, troughcolor=BG_FIELD,
                    arrowcolor=FG_GRAY, borderwidth=0)

        # Boutons d'action personnalisés
        s.configure("TButton", font=("Segoe UI", 9, "bold"),
                    borderwidth=0, padding=[14, 8], relief="flat")
        s.configure("Primary.TButton", background=FG_ACCENT, foreground=FG_LIGHT)
        s.map("Primary.TButton", background=[("active", "#5148e8")])

        s.configure("Success.TButton", background="#059669", foreground=FG_LIGHT)
        s.map("Success.TButton", background=[("active", "#047857")])

        s.configure("Danger.TButton", background="#dc2626", foreground=FG_LIGHT)
        s.map("Danger.TButton", background=[("active", "#b91c1c")])

        s.configure("Ghost.TButton", background=BG_FIELD, foreground=FG_GRAY)
        s.map("Ghost.TButton", background=[("active", BORDER)],
              foreground=[("active", FG_LIGHT)])

    # ── Construction de l'interface utilisateur ──────────────────────────────
    def _build_ui(self):
        """Assemble l'en-tête, les onglets et la barre de statut."""
        self._create_header()
        self._create_notebook()
        self._create_statusbar()

    # ── En-tête ──────────────────────────────────────────────────────────────
    def _create_header(self):
        """Crée le bandeau supérieur de l'application."""
        hdr = tk.Frame(self.root, bg=BG_HEADER, height=70)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)

        # Bande décorative Indigo à gauche
        accent_bar = tk.Frame(hdr, bg=FG_ACCENT, width=5)
        accent_bar.pack(side=tk.LEFT, fill=tk.Y)

        # Logo (chargé dynamiquement s'il existe)
        logo_path = os.path.join(os.path.dirname(__file__), "library_logo.png")
        if os.path.isfile(logo_path):
            try:
                img = tk.PhotoImage(file=logo_path)
                lbl = tk.Label(hdr, image=img, bg=BG_HEADER)
                lbl.image = img
                lbl.pack(side=tk.LEFT, padx=12)
            except Exception:
                pass

        # Titre de l'application
        tk.Label(hdr, text="📚  BIBLIOTHÈQUE INTELLIGENTE",
                 font=("Segoe UI", 17, "bold"),
                 bg=BG_HEADER, fg=FG_LIGHT).pack(side=tk.LEFT, padx=18)

        # Tagline à droite
        tk.Label(hdr, text="🤖  Chatbot IA · Gestion moderne",
                 font=("Segoe UI", 10, "italic"),
                 bg=BG_HEADER, fg=FG_ACCENT).pack(side=tk.RIGHT, padx=24)

    # ── Onglets ──────────────────────────────────────────────────────────────
    def _create_notebook(self):
        """Crée le système d'onglets (Catalogue et Chatbot)."""
        wrapper = ttk.Frame(self.root, style="Root.TFrame")
        wrapper.pack(fill=tk.BOTH, expand=True, padx=16, pady=(12, 0))

        self.notebook = ttk.Notebook(wrapper)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self._create_catalogue_tab()
        self._create_chatbot_tab()

    # ── Onglet Catalogue (CRUD) ──────────────────────────────────────────────
    def _create_catalogue_tab(self):
        """Crée l'onglet de gestion du catalogue de livres."""
        tab = ttk.Frame(self.notebook, style="Root.TFrame")
        self.notebook.add(tab, text="  📖  CATALOGUE  ")

        # ── Colonne gauche : formulaire de saisie ──
        left = ttk.LabelFrame(tab, text="  ✏️  Fiche Livre")
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True,
                  padx=(0, 8), pady=8)

        fields_meta = [
            ("titre",                "📝  Titre du livre"),
            ("auteur",               "👤  Auteur"),
            ("categorie",            "🏷️  Catégorie"),
            ("annee_publication",    "📅  Année de publication"),
            ("quantite_disponible",  "📦  Quantité d'exemplaires"),
            ("statut",               "🔖  Statut"),
            ("date_retour",          "🗓️  Date de retour (JJ/MM/AAAA)"),
        ]

        self.book_entries = {}
        entry_cfg = dict(bg=BG_FIELD, fg=FG_LIGHT,
                         insertbackground=FG_LIGHT,
                         relief="flat", bd=0,
                         highlightthickness=1,
                         highlightbackground=BORDER,
                         highlightcolor=FG_ACCENT,
                         font=("Segoe UI", 10))

        # Génération dynamique des champs du formulaire
        for field, label in fields_meta:
            ttk.Label(left, text=label, style="Sub.TLabel").pack(
                anchor=tk.W, pady=(8, 2))

            if field == "categorie":
                w = ttk.Combobox(left, values=Book.VALID_CATEGORIES,
                                 width=32, state="readonly")
                w.pack(fill=tk.X, pady=(0, 4))
                w.set("")
            elif field == "statut":
                w = ttk.Combobox(left, values=Book.VALID_STATUTS,
                                 width=32, state="readonly")
                w.pack(fill=tk.X, pady=(0, 4))
                w.set("")
            else:
                w = tk.Entry(left, width=34, **entry_cfg)
                w.pack(fill=tk.X, pady=(0, 4))

            self.book_entries[field] = w

        # Boutons d'actions du formulaire
        bf = ttk.Frame(left)
        bf.pack(fill=tk.X, pady=(14, 0))
        ttk.Button(bf, text="➕  Ajouter",  style="Primary.TButton",
                   command=self._add_book).pack(side=tk.LEFT, padx=3,
                                                fill=tk.X, expand=True)
        ttk.Button(bf, text="✏️  Modifier", style="Success.TButton",
                   command=self._update_book).pack(side=tk.LEFT, padx=3,
                                                   fill=tk.X, expand=True)
        ttk.Button(bf, text="🗑️  Vider",   style="Ghost.TButton",
                   command=self._clear_fields).pack(side=tk.LEFT, padx=3,
                                                    fill=tk.X, expand=True)

        # ── Colonne droite : Liste et recherche ──
        right = ttk.LabelFrame(tab, text="  📋  Catalogue des Livres")
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True,
                   padx=(8, 0), pady=8)

        # Barre de recherche de livre
        sf = tk.Frame(right, bg=BG_CARD)
        sf.pack(fill=tk.X, pady=(0, 10))
        tk.Label(sf, text="🔍", bg=BG_CARD, fg=FG_ACCENT,
                 font=("Segoe UI", 12)).pack(side=tk.LEFT, padx=(0, 6))
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *_: self._search_books())
        se = tk.Entry(sf, textvariable=self.search_var, bg=BG_FIELD,
                      fg=FG_LIGHT, insertbackground=FG_LIGHT, relief="flat",
                      bd=0, highlightthickness=1, highlightbackground=BORDER,
                      highlightcolor=FG_ACCENT, font=("Segoe UI", 10))
        se.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Listbox avec barre de défilement
        lf = tk.Frame(right, bg=BG_CARD)
        lf.pack(fill=tk.BOTH, expand=True)
        sb = ttk.Scrollbar(lf)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.book_listbox = tk.Listbox(
            lf, yscrollcommand=sb.set,
            font=("Consolas", 10), bg=BG_LIST, fg=FG_LIGHT,
            selectbackground=FG_ACCENT, selectforeground="#fff",
            highlightbackground=BORDER, highlightcolor=FG_ACCENT,
            borderwidth=0, relief="flat", activestyle="none",
            selectborderwidth=0)
        self.book_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.book_listbox.bind("<<ListboxSelect>>", self._on_book_select)
        sb.config(command=self.book_listbox.yview)

        # Bouton supprimer livre
        ttk.Button(right, text="🗑️  Supprimer le livre sélectionné",
                   style="Danger.TButton",
                   command=self._delete_book).pack(fill=tk.X, pady=(12, 0))

    # ── Onglet Chatbot ───────────────────────────────────────────────────────
    def _create_chatbot_tab(self):
        """Crée l'interface de conversation avec l'IA."""
        tab = ttk.Frame(self.notebook, style="Root.TFrame")
        self.notebook.add(tab, text="  🤖  CHATBOT IA  ")

        # Zone d'affichage des messages
        hist_frame = ttk.LabelFrame(tab, text="  💬  Conversation")
        hist_frame.pack(fill=tk.BOTH, expand=True, padx=4, pady=(8, 4))

        self.chat_history = scrolledtext.ScrolledText(
            hist_frame, height=18, font=("Segoe UI", 10),
            bg="#0d1520", fg=FG_LIGHT,
            selectbackground=FG_ACCENT, insertbackground="#fff",
            highlightbackground=BORDER, highlightcolor=FG_ACCENT,
            borderwidth=0, relief="flat", wrap=tk.WORD,
            state=tk.DISABLED)
        self.chat_history.pack(fill=tk.BOTH, expand=True)

        # Configuration des couleurs et styles des messages de la discussion
        self.chat_history.tag_configure(
            "user_lbl", foreground=FG_ACCENT, font=("Segoe UI", 10, "bold"))
        self.chat_history.tag_configure(
            "user_msg", foreground="#c7d2fe", font=("Segoe UI", 10))
        self.chat_history.tag_configure(
            "bot_lbl", foreground=FG_GREEN, font=("Segoe UI", 10, "bold"))
        self.chat_history.tag_configure(
            "bot_msg", foreground="#d1fae5", font=("Segoe UI", 10))
        self.chat_history.tag_configure(
            "err", foreground=FG_RED, font=("Segoe UI", 10, "italic"))
        self.chat_history.tag_configure(
            "sep", foreground=BORDER)

        # Initialisation et chargement de l'accueil IA dynamique
        self._append_welcome()

        # Zone de saisie de l'utilisateur
        inp_frame = ttk.LabelFrame(tab, text="  ✍️  Votre message")
        inp_frame.pack(fill=tk.X, padx=4, pady=(4, 8))

        isf = ttk.Frame(inp_frame)
        isf.pack(fill=tk.X, pady=(0, 8))
        isb = ttk.Scrollbar(isf)
        isb.pack(side=tk.RIGHT, fill=tk.Y)

        self.chat_input = tk.Text(
            isf, height=3, font=("Segoe UI", 10),
            bg=BG_FIELD, fg=FG_LIGHT, insertbackground=FG_LIGHT,
            selectbackground=FG_ACCENT, selectforeground="#fff",
            highlightbackground=BORDER, highlightcolor=FG_ACCENT,
            borderwidth=0, relief="flat", wrap=tk.WORD,
            yscrollcommand=isb.set)
        self.chat_input.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.chat_input.bind("<Return>", self._on_enter)
        self.chat_input.bind("<Shift-Return>", lambda e: None)
        isb.config(command=self.chat_input.yview)

        # Boutons d'action du chat
        cbf = ttk.Frame(inp_frame)
        cbf.pack(fill=tk.X)
        ttk.Button(cbf, text="📤  Envoyer", style="Primary.TButton",
                   command=self._send_message).pack(side=tk.LEFT, padx=3)
        ttk.Button(cbf, text="🗑️  Effacer l'historique",
                   style="Ghost.TButton",
                   command=self._clear_chat).pack(side=tk.LEFT, padx=3)
        tk.Label(cbf, text="↵ Entrée pour envoyer  |  Maj+Entrée = saut de ligne",
                 bg=BG_CARD, fg=FG_GRAY,
                 font=("Segoe UI", 8)).pack(side=tk.RIGHT, padx=8)

    # ── Barre d'état ─────────────────────────────────────────────────────────
    def _create_statusbar(self):
        """Crée la barre de statut en bas de la fenêtre."""
        self.status_var = tk.StringVar(value="  ✅  Système prêt")
        bar = tk.Frame(self.root, bg="#0d1117", height=28)
        bar.pack(side=tk.BOTTOM, fill=tk.X)
        bar.pack_propagate(False)

        # Petite bordure supérieure colorée
        tk.Frame(bar, bg=FG_ACCENT, height=2).pack(fill=tk.X, side=tk.TOP)

        tk.Label(bar, textvariable=self.status_var,
                 bg="#0d1117", fg=FG_GRAY,
                 font=("Segoe UI", 9), anchor="w").pack(
                     side=tk.LEFT, padx=12, fill=tk.Y)

    # ── Helpers et Événements Chatbot ─────────────────────────────────────────
    def _append_welcome(self):
        """Génère un message d'accueil dynamique via Ollama dans un thread d'arrière-plan."""
        self.chat_history.config(state=tk.NORMAL)
        self.chat_history.insert(tk.END, "━" * 60 + "\n", "sep")
        self.chat_history.insert(tk.END, "🤖  Assistant Bibliothèque\n", "bot_lbl")
        self.chat_history.insert(tk.END, "⏳  Initialisation de l'assistant...\n", "bot_msg")
        self.chat_history.insert(tk.END, "━" * 60 + "\n\n", "sep")
        self.chat_history.config(state=tk.DISABLED)

        # Générer le message de bienvenue dynamiquement via Ollama dans un thread
        import threading
        def _load_greeting():
            try:
                greeting = self.chatbot.chat("Bonjour")
                self.root.after(0, lambda: self._replace_loading_with_greeting(greeting))
            except Exception:
                pass
        threading.Thread(target=_load_greeting, daemon=True).start()

    def _replace_loading_with_greeting(self, greeting: str):
        """Remplace le message de chargement temporaire par l'accueil généré par Ollama."""
        self.chat_history.config(state=tk.NORMAL)
        # Supprimer le message temporaire
        self.chat_history.delete("1.0", tk.END)
        # Écrire l'accueil généré par l'IA
        self.chat_history.insert(tk.END, "━" * 60 + "\n", "sep")
        self.chat_history.insert(tk.END, "🤖  Assistant Bibliothèque\n", "bot_lbl")
        self.chat_history.insert(tk.END, f"{greeting}\n", "bot_msg")
        self.chat_history.insert(tk.END, "━" * 60 + "\n\n", "sep")
        self.chat_history.config(state=tk.DISABLED)
        self.chat_history.see(tk.END)
        self.status_var.set("  ✅  Système prêt")

    def _on_enter(self, event):
        """Gère l'envoi du message lors de la pression sur Entrée."""
        if not event.state & 0x1:  # Si la touche Maj n'est pas enfoncée
            self._send_message()
            return "break"

    def _send_message(self):
        """Envoie le message saisi par l'utilisateur à Ollama."""
        msg = self.chat_input.get("1.0", tk.END).strip()
        if not msg:
            return
        self.chat_input.delete("1.0", tk.END)

        self.chat_history.config(state=tk.NORMAL)
        self.chat_history.insert(tk.END, "\n👤  Vous\n", "user_lbl")
        self.chat_history.insert(tk.END, f"{msg}\n", "user_msg")
        self.chat_history.config(state=tk.DISABLED)
        self.chat_history.see(tk.END)

        self.status_var.set("  💬  L'assistant réfléchit…")
        
        # Exécuter l'appel réseau à Ollama dans un thread pour éviter de figer la GUI Tkinter
        import threading
        def call_ollama():
            try:
                resp = self.chatbot.chat(msg)
                self.root.after(0, lambda: self._insert_bot_response(resp))
            except Exception as e:
                self.root.after(0, lambda: self._insert_bot_error(e))
                
        threading.Thread(target=call_ollama, daemon=True).start()

    def _insert_bot_response(self, resp):
        """Affiche la réponse du chatbot IA dans l'historique."""
        self.chat_history.config(state=tk.NORMAL)
        self.chat_history.insert(tk.END, "\n🤖  Assistant\n", "bot_lbl")
        self.chat_history.insert(tk.END, f"{resp}\n", "bot_msg")
        self.chat_history.insert(tk.END, "\n" + "─" * 55 + "\n", "sep")
        self.chat_history.config(state=tk.DISABLED)
        self.chat_history.see(tk.END)
        self.status_var.set("  ✅  Système prêt")

    def _insert_bot_error(self, e):
        """Affiche un message d'erreur réseau ou système dans le chat."""
        self.chat_history.config(state=tk.NORMAL)
        self.chat_history.insert(tk.END, f"\n⚠️  Erreur : {e}\n", "err")
        self.chat_history.insert(tk.END, "\n" + "─" * 55 + "\n", "sep")
        self.chat_history.config(state=tk.DISABLED)
        self.chat_history.see(tk.END)
        self.status_var.set("  ❌  Une erreur est survenue")

    def _clear_chat(self):
        """Efface la zone de discussion et réinitialise l'historique IA."""
        self.chat_history.config(state=tk.NORMAL)
        self.chat_history.delete("1.0", tk.END)
        self.chat_history.config(state=tk.DISABLED)
        self.chatbot.clear_history()
        self._append_welcome()
        self.status_var.set("  🗑️  Historique effacé")

    # ── Helpers de gestion du Catalogue ──────────────────────────────────────
    def _fmt_book(self, b) -> str:
        """Formatte la ligne d'un livre pour l'affichage de la listbox."""
        retour = f" (retour: {b['date_retour']})" if b['statut'] == 'emprunté' and b['date_retour'] else ""
        icon = "●"
        return f"  {icon}  ID:{b['id_livre']:03d}  {b['titre']} — {b['auteur']}{retour}"

    def _populate_book_list(self):
        """Remplit la Listbox avec tous les livres de la BD et applique une couleur dynamique."""
        self.book_listbox.delete(0, tk.END)
        books = self.db.fetch_all_books()
        if not books:
            self.book_listbox.insert(tk.END, "  Aucun livre dans le catalogue.")
            return
        for idx, b in enumerate(books):
            self.book_listbox.insert(tk.END, self._fmt_book(b))
            
            # Appliquer une couleur en fonction du statut du livre
            status = b['statut'].lower()
            if status == 'disponible':
                color = FG_GREEN
            elif status == 'emprunté':
                color = FG_RED
            else:  # réservé
                color = FG_GOLD
            self.book_listbox.itemconfig(idx, fg=color)

    def _search_books(self):
        """Filtre en temps réel les livres affichés en fonction de la barre de recherche."""
        term = self.search_var.get().strip()
        self.book_listbox.delete(0, tk.END)
        books = self.db.search_books(term) if term else self.db.fetch_all_books()
        if not books:
            self.book_listbox.insert(tk.END, "  Aucun résultat.")
            return
        for idx, b in enumerate(books):
            self.book_listbox.insert(tk.END, self._fmt_book(b))
            
            # Appliquer une couleur dynamique
            status = b['statut'].lower()
            if status == 'disponible':
                color = FG_GREEN
            elif status == 'emprunté':
                color = FG_RED
            else:  # réservé
                color = FG_GOLD
            self.book_listbox.itemconfig(idx, fg=color)

    def _on_book_select(self, _event):
        """Remplir le formulaire avec les valeurs du livre sélectionné dans la liste."""
        sel = self.book_listbox.curselection()
        if not sel:
            return
        txt = self.book_listbox.get(sel[0])
        try:
            # Récupérer l'ID numérique à partir du texte formaté
            book_id = int(txt.strip().split("ID:")[1].split()[0])
            b = self.db.fetch_book_by_id(book_id)
            if not b:
                return
            # Insérer les données dans les champs de saisie
            for k in ("titre", "auteur", "annee_publication",
                      "quantite_disponible", "date_retour"):
                w = self.book_entries[k]
                w.delete(0, tk.END)
                v = b[k] if b[k] is not None else ""
                w.insert(0, str(v))
            self.book_entries["categorie"].set(b["categorie"] if b["categorie"] is not None else "")
            self.book_entries["statut"].set(b["statut"] if b["statut"] is not None else "")
            self.current_book_id = book_id
        except (ValueError, IndexError, TypeError):
            pass

    def _get_form(self) -> dict:
        """Récupère les informations saisies dans les formulaires."""
        return {
            "titre":               self.book_entries["titre"].get().strip(),
            "auteur":              self.book_entries["auteur"].get().strip(),
            "categorie":           self.book_entries["categorie"].get(),
            "annee_publication":   self.book_entries["annee_publication"].get(),
            "quantite_disponible": self.book_entries["quantite_disponible"].get(),
            "statut":              self.book_entries["statut"].get(),
            "date_retour":         self.book_entries["date_retour"].get().strip(),
        }

    def _add_book(self):
        """Ajoute un nouveau livre au catalogue après validation."""
        f = self._get_form()
        try:
            annee = int(f["annee_publication"])
            qte   = int(f["quantite_disponible"])
        except ValueError:
            messagebox.showerror("Erreur", "L'année et la quantité doivent être des nombres.")
            return
        b = Book(titre=f["titre"], auteur=f["auteur"],
                 categorie=f["categorie"], annee_publication=annee,
                 quantite_disponible=qte, date_retour=f["date_retour"])
        
        ok, msg = b.validate()
        if not ok:
            messagebox.showerror("Validation", msg)
            return
        if self.db.fetch_book_by_title(f["titre"]):
            messagebox.showerror("Doublon", f"'{f['titre']}' existe déjà.")
            return
            
        self.db.insert_book(f["titre"], f["auteur"], f["categorie"],
                             annee, qte, b.date_retour)
        messagebox.showinfo("Succès", f"Livre '{f['titre']}' ajouté !")
        self._clear_fields()
        self._populate_book_list()
        self.status_var.set(f"  ✅  Livre ajouté : {f['titre']}")

    def _update_book(self):
        """Modifie les informations du livre sélectionné."""
        if not hasattr(self, "current_book_id"):
            messagebox.showwarning("Sélection", "Sélectionnez un livre dans la liste.")
            return
        f = self._get_form()
        try:
            annee = int(f["annee_publication"])
            qte   = int(f["quantite_disponible"])
        except ValueError:
            messagebox.showerror("Erreur", "L'année et la quantité doivent être des nombres.")
            return
        b = Book(titre=f["titre"], auteur=f["auteur"],
                 categorie=f["categorie"], annee_publication=annee,
                 quantite_disponible=qte, statut=f["statut"],
                 date_retour=f["date_retour"])
        
        ok, msg = b.validate()
        if not ok:
            messagebox.showerror("Validation", msg)
            return
            
        self.db.update_book(self.current_book_id, titre=f["titre"],
                             auteur=f["auteur"], categorie=f["categorie"],
                             annee_publication=annee, quantite_disponible=qte,
                             statut=f["statut"], date_retour=b.date_retour)
        messagebox.showinfo("Succès", "Fiche livre mise à jour !")
        self._clear_fields()
        self._populate_book_list()
        self.status_var.set(f"  ✅  Livre mis à jour : {f['titre']}")

    def _delete_book(self):
        """Supprime le livre sélectionné après confirmation."""
        sel = self.book_listbox.curselection()
        if not sel:
            messagebox.showwarning("Sélection", "Sélectionnez un livre à supprimer.")
            return
        txt = self.book_listbox.get(sel[0])
        try:
            book_id = int(txt.strip().split("ID:")[1].split()[0])
        except (ValueError, IndexError):
            messagebox.showerror("Erreur", "Impossible de lire l'ID.")
            return
        if messagebox.askyesno("Confirmation", "Supprimer définitivement ce livre ?"):
            self.db.delete_book(book_id)
            messagebox.showinfo("Succès", "Livre supprimé.")
            self._clear_fields()
            self._populate_book_list()
            self.status_var.set("  🗑️  Livre supprimé")

    def _clear_fields(self):
        """Vide tous les champs de saisie du formulaire."""
        for w in self.book_entries.values():
            if isinstance(w, ttk.Combobox):
                w.set("")
            else:
                w.delete(0, tk.END)
        if hasattr(self, "current_book_id"):
            delattr(self, "current_book_id")


def main():
    """Point d'entrée principal de l'application."""
    root = tk.Tk()
    LibraryGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
