// Bound to one immutable view of the client's four photos per desk refresh.
(() => {
  let rev;
  window.FolioBridge = Object.freeze({
    async list() {
      if (rev) throw Error('Reload');
      const res = await fetch('/photos', {cache:'no-store'});
      if (!res.ok) throw Error('Incomplete');
      const data = await res.json();
      rev = data.rev;
      return data.photos;
    },
    async submit(yearAmounts) {
      if (!rev) throw Error('Reload');
      const data = Object.fromEntries([2022,2023,2024,2025].map(y=>{
        const value = yearAmounts[y];
        if (!/^(?:0|[1-9]\d{0,8})(?:\.\d{1,2})?$/.test(String(value))) throw Error('Review');
        return [y, String(value)];
      }));
      const r = await fetch('/review', {method:'POST',headers:{
        'Content-Type':'application/json','If-Match':'"'+rev+'"'
      },body:JSON.stringify(data)});
      if (!r.ok) throw Error('Reload');
      return {ok:true};
    }
  });
})();
