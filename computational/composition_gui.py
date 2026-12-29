"""Local review interface: no network, no automatic export."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from PIL import Image, ImageTk
import composition as c
import editorial as ed
import detail_review as dr
import numpy as np

class Editor:
    def __init__(self,root):
        self.root=root; root.title('Alpha Unlocked • Composition Studio'); self.a=None; self.queue=[]; self.index=0; self.mask=None; self.pref=Path.home()/'.alpha-unlocked/composition.json'
        self.undo_stack, self.redo_stack = [], []
        for key, action in (("<Control-o>",self.open), ("<Control-z>",self.undo),
                            ("<Control-Shift-Z>",self.redo), ("<Command-z>",self.undo),
                            ("<Command-Shift-Z>",self.redo)):
            root.bind(key, lambda event, fn=action: self.safe(fn))
        bar=ttk.Frame(root); bar.pack(fill='x'); self.format=tk.StringVar(value='original'); self.aggression=tk.DoubleVar(value=0.); self.minimum=tk.StringVar(value='8'); self.status=tk.StringVar(value='Open photographs to begin')
        for name,fn in [('Open photos',self.open),('Next / reject',self.next),('Analyze',self.rank),('Straighten',self.rotate),('Perspective',self.perspective),('Undo',self.undo),('Redo',self.redo),('Reset',self.reset),('Approve & export',self.save),('Editorial profiles',self.editorial)]: ttk.Button(bar,text=name,command=lambda f=fn:self.safe(f)).pack(side='left')
        opts=ttk.Frame(root); opts.pack(fill='x'); ttk.Combobox(opts,textvariable=self.format,values=list(c.FORMATS),state='readonly',width=12).pack(side='left'); ttk.Label(opts,text='Crop strength').pack(side='left'); ttk.Scale(opts,from_=0,to=1,variable=self.aggression).pack(side='left'); ttk.Label(opts,text='Minimum MP').pack(side='left'); ttk.Entry(opts,textvariable=self.minimum,width=6).pack(side='left')
        self.views=ttk.Frame(root); self.views.pack(); self.left=ttk.Label(self.views); self.left.pack(side='left'); self.right=ttk.Label(self.views); self.right.pack(side='left'); self.list=tk.Listbox(root,height=7); self.list.pack(fill='x'); self.list.bind('<<ListboxSelect>>',lambda e:self.safe(self.select)); self.fields=[tk.StringVar() for _ in range(4)]; row=ttk.Frame(root); row.pack();
        for name,var in zip(('X','Y','Width','Height'),self.fields): ttk.Label(row,text=name).pack(side='left'); ttk.Entry(row,textvariable=var,width=8).pack(side='left')
        ttk.Button(row,text='Preview manual crop',command=lambda:self.safe(self.show)).pack(side='left'); ttk.Label(root,textvariable=self.status,wraplength=900).pack(fill='x')
    def safe(self,fn):
        try: fn()
        except Exception as e: messagebox.showerror('Composition Studio',str(e))
    def open(self):
        paths=filedialog.askopenfilenames();
        if paths: self.queue=list(paths); self.index=0; self.reset()
    def next(self):
        if self.index+1<len(self.queue): self.index+=1; self.reset()
        else: self.status.set('End of selection')
    def reset(self):
        self.undo_stack.clear(); self.redo_stack.clear()
        self.path=self.queue[self.index]; self.original=c.load(self.path); self.a=self.original; self.mask=None; self.rank()
    def minpx(self): return int(float(self.minimum.get())*1e6)
    def rank(self):
        if self.a is None:return
        self.info=c.analyze(self.a); self.crops=c.propose(self.a,self.info,self.format.get(),self.aggression.get(),self.minpx(),c.preferences(self.pref)); self.list.delete(0,'end')
        if self.mask is not None: self.crops=[x for x in self.crops if self.mask[x.y:x.y+x.h,x.x:x.x+x.w].all()]
        for x in self.crops:self.list.insert('end',f'{x.style}: {x.w} × {x.h} | {x.score:.3f}')
        if self.crops:self.list.selection_set(0); self.select()
        else:self.status.set('No safe candidate. Change format or crop strength; protected details will not be cut.')
    def select(self):
        if not self.list.curselection():return
        x=self.crops[self.list.curselection()[0]]
        for v,n in zip(self.fields,(x.x,x.y,x.w,x.h)):v.set(str(n))
        self.show()
    def crop(self):return c.Crop(*(int(v.get()) for v in self.fields))
    def show(self):
        x=self.crop(); h,w=self.a.shape[:2]
        if not c.valid(x,w,h,self.info['boxes'],self.minpx(),1-.65*self.aggression.get()):raise ValueError('Unsafe crop')
        if self.mask is not None and not self.mask[x.y:x.y+x.h,x.x:x.x+x.w].all():raise ValueError('Empty border')
        for widget,a in ((self.left,self.original),(self.right,self.a[x.y:x.y+x.h,x.x:x.x+x.w])):
            im=Image.fromarray(c.preview(a,520)); im.thumbnail((520,400)); widget.photo=ImageTk.PhotoImage(im); widget.configure(image=widget.photo)
        self.status.set(f'{Path(self.path).name} | {x.pixels/1e6:.2f} MP | {len(self.info["boundary_flags"])} boundary flags | left original, right proposal')
    def apply_geometry(self, image, mask):
        self.undo_stack.append((self.a,self.mask))
        self.redo_stack.clear()
        self.a,self.mask = image,mask
        self.rank()

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append((self.a,self.mask))
            self.a,self.mask = self.undo_stack.pop()
            self.rank()

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append((self.a,self.mask))
            self.a,self.mask = self.redo_stack.pop()
            self.rank()

    def rotate(self):
        if self.mask is not None:raise ValueError('Reset before another rotation')
        angle=self.info['horizon'];
        if angle is None:raise ValueError('No confident horizontal line consensus')
        if self.info['boxes']:raise ValueError('Protected details present; rotation withheld pending geometry review')
        if not messagebox.askyesno('Resampling warning','Straightening resamples pixels and may reduce fine detail. Keep the original for maximum fidelity. Continue?'):return
        self.apply_geometry(*c.straighten(self.a,angle))
    def perspective(self):
        if self.mask is not None or self.a is not self.original: raise ValueError('Reset before applying geometry')
        if self.info['boxes']: raise ValueError('Protected details present; perspective correction withheld')
        text=simpledialog.askstring('Perspective','Enter four normalized corners clockwise, starting top-left: x,y x,y x,y x,y')
        if not text:return
        q=[tuple(map(float,v.split(','))) for v in text.split()]; b=c.perspective(self.a,q)
        if b.shape[0]*b.shape[1]<max(self.minpx(),self.original.shape[0]*self.original.shape[1]*(1-.65*self.aggression.get())):raise ValueError('Geometry would lose too much resolution')
        if not messagebox.askyesno('Resampling warning','Perspective correction resamples pixels and may reduce fine detail. Continue?'):return
        self.apply_geometry(b,None)
    def editorial(self):
        if self.a is None: return
        source=self.path; original=ed.load_srgb(source)
        win=tk.Toplevel(self.root); win.title('Editorial review — full native frame')
        profile=tk.StringVar(value='Maximum Fidelity'); strength=tk.DoubleVar(value=0.)
        ttk.Combobox(win,textvariable=profile,values=list(ed.PROFILES),state='readonly').pack()
        ttk.Scale(win,from_=0,to=1,variable=strength).pack(fill='x')
        ttk.Label(win,text='Experimental processing. Zero strength preserves the decoded pixels.').pack()
        views=ttk.Frame(win);views.pack(); labels=[ttk.Label(views),ttk.Label(views)]
        for label in labels:label.pack(side='left')
        state={}
        metrics=tk.StringVar(value='')
        ttk.Label(win,textvariable=metrics,wraplength=900).pack()
        coords=[tk.StringVar(value='0'),tk.StringVar(value='0')]
        controls=ttk.Frame(win);controls.pack()
        for name,var in zip(('Native X','Native Y'),coords):
            ttk.Label(controls,text=name).pack(side='left');ttk.Entry(controls,textvariable=var,width=8).pack(side='left')
        def native():
            if state.get('settings')!=(profile.get(),strength.get()):raise ValueError('Preview current settings first')
            x,y=(int(v.get()) for v in coords); h,w=original.shape[:2]
            if not 0<=x<w or not 0<=y<h:raise ValueError('Coordinates outside frame')
            pw,ph=min(384,w-x),min(384,h-y)
            patches=[dr.region(a,x,y,pw,ph) for a in (original,state['image'])]
            for label,a in zip(labels,patches):
                im=Image.fromarray((a.astype(np.uint32)//257).astype(np.uint8));label.photo=ImageTk.PhotoImage(im);label.configure(image=label.photo)
            if min(pw,ph)>=8:
                m,n=map(dr.patch_metrics,patches);metrics.set(f'Native pixel view {pw} × {ph} | gradient RMS {m["gradient_rms"]:.5f} → {n["gradient_rms"]:.5f}; residual RMS {m["residual_rms"]:.5f} → {n["residual_rms"]:.5f}. Higher values may mean noise, not detail.')
        ttk.Button(controls,text='Inspect native pixels',command=lambda:self.safe(native)).pack(side='left')
        def review():
            b=ed.process(original,profile.get(),strength.get()); report=dr.compare(original,b);state.update(image=b,settings=(profile.get(),strength.get()),report=report)
            metrics.set(f'Changed pixels: {report["changed"]:,}; new highlight clipping: {report["new_highlight_clipped"]:,}; new black clipping: {report["new_black_clipped"]:,}. Changes require review.')
            for label,a in zip(labels,(original,b)):
                im=Image.fromarray(c.preview(a,650));im.thumbnail((650,450));label.photo=ImageTk.PhotoImage(im);label.configure(image=label.photo)
        def save():
            if state.get('settings')!=(profile.get(),strength.get()):raise ValueError('Preview current settings before exporting')
            if state['report']['blocked']:raise ValueError('New clipping detected; export blocked. Reduce strength or use Maximum Fidelity.')
            if not state['report']['automatic_accept'] and not messagebox.askyesno('Confirm experimental edit','Native detail improvement is not proven. Approve this separate derivative?'):return
            dest=filedialog.asksaveasfilename(defaultextension='.tif',initialfile=Path(source).stem+'_editorial.tif',filetypes=[('TIFF','*.tif')])
            if dest:
                b=state['image'];h,w=b.shape[:2];c.export(source,b,c.Crop(0,0,w,h),dest,min_pixels=w*h,min_fraction=1)
        ttk.Button(win,text='Preview full-resolution processing',command=lambda:self.safe(review)).pack()
        ttk.Button(win,text='Approve separate TIFF',command=lambda:self.safe(save)).pack()
        review()
    def save(self):
        x=self.crop(); dest=filedialog.asksaveasfilename(defaultextension='.tif',initialfile=Path(self.path).stem+'_composition.tif',filetypes=[('TIFF','*.tif')]);
        if not dest:return
        c.export(self.path,self.a,x,dest,self.info['boxes'],max(self.minpx(),int(self.original.shape[0]*self.original.shape[1]*(1-.65*self.aggression.get()))),1-.65*self.aggression.get(),self.mask)
        match=next((v for v in self.crops if (v.x,v.y,v.w,v.h)==(x.x,x.y,x.w,x.h)),None)
        if match:c.preferences(self.pref,match.style)
        self.status.set('Exported '+dest)
if __name__=='__main__':
    root=tk.Tk(); Editor(root); root.mainloop()
