"""Read-only local review of verified linear-sRGB RAW bundles."""
import tkinter as tk
from tkinter import filedialog,messagebox
from PIL import Image,ImageTk
from integrated_quality import mapped_bundle,preview_region


def main():
    root=tk.Tk();root.title('ALPHA UNLOCKED — verified RAW review'); state={}; x=tk.StringVar(value='0');y=tk.StringVar(value='0'); info=tk.StringVar(value='Open a verified linear-sRGB review bundle. No export or edits.');
    def close_bundle():
        if 'ctx' in state: state.pop('ctx').__exit__(None,None,None)
        state.clear()
        for label in labels:label.configure(image="")
        info.set("No verified bundle open.")
    def show():
        try:
            a,b=preview_region(state['a'],state['b'],int(x.get()),int(y.get()))
            state['photos']=[ImageTk.PhotoImage(Image.fromarray(v)) for v in (a,b)]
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
    tk.Button(root,text='Open verified bundle',command=open_bundle).pack(); controls=tk.Frame(root);controls.pack()
    for name,var in [('X',x),('Y',y)]:tk.Label(controls,text=name).pack(side='left');tk.Entry(controls,textvariable=var,width=8).pack(side='left')
    tk.Button(controls,text='Inspect native pixels',command=show).pack(side='left'); panel=tk.Frame(root);panel.pack();labels=[]
    for name in ('Reference','Candidate'):
        col=tk.Frame(panel);col.pack(side='left');tk.Label(col,text=name).pack();label=tk.Label(col);label.pack();labels.append(label)
    tk.Label(root,textvariable=info,wraplength=650).pack();root.protocol('WM_DELETE_WINDOW',lambda:(close_bundle(),root.destroy()));root.mainloop()

if __name__=='__main__':main()
