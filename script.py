

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
from datetime import datetime
import os, csv, hashlib, secrets, random, string

DATA_FILE = "revenu.json"
CONFIG_FILE = "config.json"

# -------------------------
# Sécurité mot de passe
# -------------------------
def make_salt(n=16): return secrets.token_hex(n)
def hash_password(password, salt): return hashlib.sha256((salt+password).encode("utf-8")).hexdigest()

def load_config():
    
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    # Pré-rempli avec mot de passe "motdepasse123"
    salt = make_salt()
    password_hash = hash_password("motdepasse123", salt)
    cfg = {"salt": salt, "password_hash": password_hash}
    save_config(cfg)
    return cfg

def save_config(cfg):
    with open(CONFIG_FILE,"w",encoding="utf-8") as f: json.dump(cfg,f,ensure_ascii=False,indent=2)

# -------------------------
# Compte
# -------------------------
def make_tx_id(): return "TX-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))

class Compte:
    def __init__(self, user_info=None, solde=0):
        default_info = {
            "nom":"TCHAKLER","prenom":"CELESTINE","telephone":"+212616910918",
            "email":"tchakletgnourom@gmail.com","adresse":"MAROC","age":19
        }
        self.user_info = user_info if user_info else default_info
        self.solde = float(solde)
        self.historique = []
        self.notes = ""

    def to_dict(self):
        return {"user_info": self.user_info,"solde":self.solde,"historique":self.historique,"notes":self.notes}

    @classmethod
    def from_dict(cls,d):
        c = cls(d.get("user_info"),d.get("solde",0))
        c.historique = d.get("historique",[])
        c.notes = d.get("notes","")
        return c

    def deposer(self, montant, description="Dépôt"):
        montant = float(montant)
        if montant <= 0: raise ValueError("Le montant doit être positif.")
        self.solde += montant
        tx = {"id": make_tx_id(),"type":"DÉPÔT","montant":montant,"date":datetime.now().isoformat(),
              "description":description,"solde":self.solde}
        self.historique.insert(0,tx)
        return tx

    def retirer(self, montant, description="Retrait"):
        montant = float(montant)
        if montant <= 0: raise ValueError("Le montant doit être positif.")
        if montant > self.solde: raise ValueError("Fonds insuffisants.")
        self.solde -= montant
        tx = {"id": make_tx_id(),"type":"RETRAIT","montant":montant,"date":datetime.now().isoformat(),
              "description":description,"solde":self.solde}
        self.historique.insert(0,tx)
        return tx

    def add_note(self,text): self.notes=text

# -------------------------
# Sauvegarde / Chargement
# -------------------------
def save_compte(compte:Compte,filename=DATA_FILE):
    try:
        with open(filename,"w",encoding="utf-8") as f: json.dump(compte.to_dict(),f,ensure_ascii=False,indent=2)
    except Exception as e: messagebox.showerror("Erreur sauvegarde",str(e))

def load_compte(filename=DATA_FILE):
    if not os.path.exists(filename):
        c = Compte() # compte pré-rempli
        save_compte(c)
        return c
    try:
        with open(filename,"r",encoding="utf-8") as f:
            data = json.load(f)
            return Compte.from_dict(data)
    except:
        return Compte()

# -------------------------
# Login
# -------------------------
class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Connexion — Gestion Revenu")
        self.geometry("420x320")
        self.resizable(False,False)
        self.cfg = load_config()
        self._build_ui()

    def _build_ui(self):
        frm = ttk.Frame(self,padding=18)
        frm.pack(expand=True,fill="both")
        ttk.Label(frm,text="Gestion Revenu",font=("Segoe UI",16,"bold")).pack(pady=(0,6))
        ttk.Label(frm,text="Mot de passe requis",font=("Segoe UI",10)).pack()
        ttk.Separator(frm,orient="horizontal").pack(fill="x",pady=12)
        ttk.Label(frm,text="Mot de passe").pack(anchor="w",pady=(6,0))
        self.entry_pass = ttk.Entry(frm,show="*"); self.entry_pass.pack(pady=6)
        ttk.Button(frm,text="Se connecter",command=self.on_login).pack(fill="x",pady=(6,4))
        ttk.Button(frm,text="Quitter",command=self.destroy).pack(fill="x",pady=(12,0))

    def on_login(self):
        pw = self.entry_pass.get()
        if hash_password(pw,self.cfg.get("salt","")) == self.cfg.get("password_hash"):
            self.destroy()
            app = App()
            app.protocol("WM_DELETE_WINDOW", lambda: (save_compte(app.compte), app.destroy()))
            app.mainloop()
        else: messagebox.showerror("Erreur","Mot de passe incorrect.")

# -------------------------
# Fenêtre principale
# -------------------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Gestion revenus — Version Surprise")
        self.geometry("980x640")
        self.compte = load_compte()
        self._build_ui()
        self.refresh_all()

    def _build_ui(self):
        container = ttk.Frame(self); container.pack(fill="both",expand=True,padx=14,pady=14)
        container.columnconfigure(0,weight=0); container.columnconfigure(1,weight=1)
        left = ttk.Frame(container,padding=12); left.grid(row=0,column=0,sticky="ns",padx=(0,10)); left.config(width=360)
        ttk.Label(left,text="Profil",font=("Segoe UI",14,"bold")).pack(anchor="w",pady=(0,8))
        self.label_info = ttk.Label(left,text="",justify="left"); self.label_info.pack(fill="x",pady=(0,12))
        ttk.Label(left,text="Solde actuel",font=("Segoe UI",10)).pack(anchor="w")
        self.label_solde = ttk.Label(left,text="0 F",font=("Segoe UI",28,"bold"),foreground="#1976D2"); self.label_solde.pack(anchor="w")
        action_frame = ttk.Frame(left,padding=6); action_frame.pack(fill="x",pady=(12,6))
        ttk.Label(action_frame,text="Montant").grid(row=0,column=0,sticky="w")
        self.entry_montant = ttk.Entry(action_frame); self.entry_montant.grid(row=0,column=1,sticky="ew",padx=6)
        ttk.Label(action_frame,text="Note (optionnelle)").grid(row=1,column=0,sticky="w",pady=(6,0))
        self.entry_desc = ttk.Entry(action_frame); self.entry_desc.grid(row=1,column=1,sticky="ew",padx=6,pady=(6,0))
        btns = ttk.Frame(action_frame); btns.grid(row=2,column=0,columnspan=2,pady=(10,0),sticky="ew"); btns.columnconfigure(0,weight=1); btns.columnconfigure(1,weight=1)
        ttk.Button(btns,text="Déposer",command=self.on_deposer).grid(row=0,column=0,sticky="ew",padx=(0,4))
        ttk.Button(btns,text="Retirer",command=self.on_retirer).grid(row=0,column=1,sticky="ew",padx=(4,0))
        ttk.Button(left,text="Exporter CSV",command=self.export_csv).pack(fill="x",pady=4)
        ttk.Button(left,text="Sauvegarder maintenant",command=self.save_now).pack(fill="x",pady=4)
        right = ttk.Frame(container,padding=8); right.grid(row=0,column=1,sticky="nsew"); right.columnconfigure(0,weight=1); right.rowconfigure(1,weight=1)
        ttk.Label(right,text="Historique des opérations",font=("Segoe UI",14,"bold")).grid(row=0,column=0,sticky="w",pady=(0,6))
        columns=("id","type","montant","date","desc","solde"); self.tree=ttk.Treeview(right,columns=columns,show="headings")
        for col in columns: self.tree.heading(col,text=col.capitalize()); self.tree.column(col,width=100)
        self.tree.grid(row=1,column=0,sticky="nsew"); vsb=ttk.Scrollbar(right,orient="vertical",command=self.tree.yview); self.tree.configure(yscroll=vsb.set); vsb.grid(row=1,column=1,sticky="ns")

    # -------------------------
    # Actions
    # -------------------------
    def refresh_all(self):
        info = self.compte.user_info
        txt=f"Nom: {info['nom']}\nPrénom: {info['prenom']}\nTéléphone: {info['telephone']}\nEmail: {info['email']}\nAdresse: {info['adresse']}\nÂge: {info['age']}"
        self.label_info.config(text=txt)
        self.label_solde.config(text=f"{self.compte.solde:,.2f} F")
        self.tree.delete(*self.tree.get_children())
        for op in self.compte.historique:
            date_str=datetime.fromisoformat(op["date"]).strftime("%Y-%m-%d %H:%M:%S")
            self.tree.insert("", "end", values=(op["id"], op["type"], f"{op['montant']:,.2f} F", date_str, op.get("description",""), f"{op['solde']:,.2f} F"))

    def on_deposer(self):
        val=self.entry_montant.get().strip(); desc=self.entry_desc.get().strip() or "Dépôt"
        if not val: messagebox.showwarning("Montant manquant","Saisis un montant"); return
        try: montant=float(val)
        except: messagebox.showerror("Erreur","Montant invalide"); return
        try: self.compte.deposer(montant,desc); save_compte(self.compte); self.refresh_all()
        except Exception as e: messagebox.showerror("Erreur",str(e))
        self.entry_montant.delete(0,"end"); self.entry_desc.delete(0,"end")

    def on_retirer(self):
        val=self.entry_montant.get().strip(); desc=self.entry_desc.get().strip() or "Retrait"
        if not val: messagebox.showwarning("Montant manquant","Saisis un montant"); return
        try: montant=float(val)
        except: messagebox.showerror("Erreur","Montant invalide"); return
        try: self.compte.retirer(montant,desc); save_compte(self.compte); self.refresh_all()
        except Exception as e: messagebox.showerror("Erreur",str(e))
        self.entry_montant.delete(0,"end"); self.entry_desc.delete(0,"end")

    def save_now(self): save_compte(self.compte); messagebox.showinfo("Sauvegarde","Données sauvegardées.")

    def export_csv(self):
        path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")])
        if not path: return
        try:
            with open(path,"w",newline="",encoding="utf-8") as csvfile:
                writer=csv.writer(csvfile)
                info=self.compte.user_info
                writer.writerow(["Nom",info["nom"]])
                writer.writerow(["Prénom",info["prenom"]])
                writer.writerow(["Téléphone",info["telephone"]])
                writer.writerow(["Email",info["email"]])
                writer.writerow(["Adresse",info["adresse"]])
                writer.writerow(["Âge",info["age"]])
                writer.writerow([])
                writer.writerow(["Date","Type","Montant","Solde après","Description"])
                for op in self.compte.historique:
                    date_str=datetime.fromisoformat(op["date"]).strftime("%Y-%m-%d %H:%M:%S")
                    writer.writerow([date_str,op["type"],op["montant"],op["solde"],op.get("description","")])
            messagebox.showinfo("Export","Historique exporté avec succès !")
        except Exception as e: messagebox.showerror("Erreur export",str(e))

# -------------------------
# Exécution
# -------------------------
if __name__=="__main__":
    login=LoginWindow(); login.mainloop()
