"""Read-only local review of verified linear-sRGB RAW bundles."""
import tkinter as tk
from tkinter import filedialog,messagebox
from PIL import Image,ImageTk
import numpy as np
import tifffile
from integrated_quality import mapped_bundle,preview_region


def main():
    root=tk.Tk();root.title('ALPHA UNLOCKED — verified RAW review'); state={}; x=tk.StringVar(value='0');y=tk.StringVar(value='0'); info=tk.StringVar(value='Open a verified linear-sRGB review bundle. No export or edits.');
    zoom = tk.IntVar(value=100)
    diff = tk.BooleanVar(value=False)
    def close_bundle():
        if 'ctx' in state: state.pop('ctx').__exit__(None,None,None)
        state.clear()
        for label in labels:label.configure(image="")
        info.set("No verified bundle open.")
    def show():
        try:
            px,py = int(x.get()),int(y.get())
            if state.get("tiff"):
                h,w = state["a"].shape[:2]
                if not (0 <= px < w and 0 <= py < h):
                    raise ValueError("Coordinates outside image")
                scale = 65535 if state["a"].dtype == np.uint16 else 1
                crops = [np.clip(state[k][py:py+256,px:px+256].astype(np.float32)/scale,0,1) for k in ("a","b")]
                if not all(np.isfinite(crop).all() for crop in crops):
                    raise ValueError("Nonfinite TIFF region")
                a,b = preview_region(*crops,0,0)
            else:
                a,b=preview_region(state['a'],state['b'],px,py)
            if diff.get():
                b = np.clip(abs(a.astype(np.int16)-b.astype(np.int16))*8,0,255).astype(np.uint8)
            factor = zoom.get()//100
            photos = [Image.fromarray(v) for v in (a,b)]
            state['photos']=[ImageTk.PhotoImage(im.resize((im.width*factor,im.height*factor),
                                                        Image.Resampling.NEAREST)) for im in photos]
            for label,photo in zip(labels,state['photos']):label.configure(image=photo)
        except Exception as e:messagebox.showerror('Review',str(e))
    def open_bundle():
        path=filedialog.askopenfilename(filetypes=[('Review bundle','*.npz')]);
        if not path:return
        close_bundle();ctx=mapped_bundle(path)
        try:
            a,b,r=ctx.__enter__();state['ctx']=ctx
            if r['provenance'].get('reference_development',{}).get('space')!='sRGB':raise ValueError('Only explicitly identified linear sRGB is supported')
            state.update(a=a,b=b);x.set('0');y.set('0');info.set(f'{a.shape[1]} × {a.shape[0]} | Native pixels | '+str(r['diagnostics']));show()
        except Exception as e:close_bundle();messagebox.showerror('Review',str(e))
    def open_tiffs():
        paths = filedialog.askopenfilenames(filetypes=[("Linear RGB TIFF", "*.tif *.tiff")])
        if not paths:
            return
        if len(paths) != 2:
            messagebox.showerror("Review", "Select a reference TIFF and a candidate TIFF")
            return
        close_bundle()
        try:
            frames = []
            for path in paths:
                data = tifffile.memmap(path, mode="r")
                if data.ndim != 3 or data.shape[-1] != 3 or data.dtype.kind not in "uf":
                    raise ValueError("Expected uncompressed linear RGB TIFF")
                frames.append(data)
            if frames[0].shape != frames[1].shape or frames[0].dtype != frames[1].dtype:
                raise ValueError("Expected equal image shapes and sample formats")
            state.update(a=frames[0],b=frames[1],tiff=True)
            x.set('0');y.set('0')
            info.set("TIFF pair in selection order. Display assumes linear sRGB.")
            show()
        except Exception as e:
            close_bundle()
            messagebox.showerror("Review",str(e))

    tk.Button(root,text='Open linear TIFF pair',command=open_tiffs).pack()
    tk.Button(root,text='Open verified bundle',command=open_bundle).pack(); controls=tk.Frame(root);controls.pack()
    for name,var in [('X',x),('Y',y)]:tk.Label(controls,text=name).pack(side='left');tk.Entry(controls,textvariable=var,width=8).pack(side='left')
    for value in (100,200):
        tk.Radiobutton(controls,text=f'{value}%',variable=zoom,value=value).pack(side='left')
    tk.Checkbutton(controls,text='Display difference ×8',variable=diff).pack(side='left')
    tk.Button(controls,text='Inspect native pixels' ,command=show).pack(side='left'); panel=tk.Frame(root);panel.pack();labels=[]
    for name in ('Reference','Candidate'):
        col=tk.Frame(panel);col.pack(side='left');tk.Label(col,text=name).pack();label=tk.Label(col);label.pack();labels.append(label)
    tk.Label(root,textvariable=info,wraplength=650).pack();root.protocol('WM_DELETE_WINDOW',lambda:(close_bundle(),root.destroy()));root.mainloop()

if __name__=='__main__':main()
