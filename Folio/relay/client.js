async function change(path, body) {
  if(document.body.inert) return;
  document.body.inert = true;
  try {
    const res = await fetch(path,{method:'POST',body,
      headers:{'If-Match':'"'+document.body.dataset.rev+'"'}});
    if (res.ok) return location.reload();
    document.querySelector('output').textContent =
        res.status===412 ? 'Changed or expired. Refresh.' : 'Try a smaller JPG or PNG.';
  } catch {
    document.querySelector('output').textContent = 'Refresh to check.';
  }
  document.body.inert = false;
}
document.querySelectorAll('input').forEach(el=>el.onchange=()=>{
  if (el.files[0]) change('/source/'+el.dataset.year, el.files[0]);
});
document.querySelector('#erase').onclick=()=>{if(confirm('Clear photos and workpaper?'))change('/erase')};
