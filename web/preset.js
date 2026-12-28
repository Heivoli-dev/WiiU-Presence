(() => {
  const form = document.querySelector('#preset')
  const field = document.querySelector('#console-ip')
  const message = document.querySelector('#feedback')
  field.oninput = () => field.setCustomValidity('')
  form.onsubmit = async event => {
    event.preventDefault()
    const ip = field.value.trim()
    const port = Number(document.querySelector('#udp').value)
    const startup = document.querySelector('#login').checked
    const parts = ip.split('.')
    const [a,b] = parts.map(Number)
    if (parts.length !== 4 || parts.some(x => !/^(0|[1-9]\d{0,2})$/.test(x) || +x > 255) ||
        !(a === 10 || a === 192 && b === 168 || a === 172 && b >= 16 && b <= 31)) {
      field.setCustomValidity('Entre une IPv4 privée, par exemple 192.168.1.25.')
      return field.reportValidity()
    }
    const button = form.querySelector('button')
    button.disabled = true
    message.textContent = 'Préparation du pack…'
    try {
      const response = await fetch('/assets/presence-base.zip')
      if (!response.ok) throw Error()
      const files = fflate.unzipSync(new Uint8Array(await response.arrayBuffer()))
      if (!files['preset.py'] || !files['WiiU Presence.command']) throw Error()
      files['connexion.json'] = fflate.strToU8(JSON.stringify({ip,port,startup},null,2))
      for (const name in files) {
        if (name.endsWith('.command')) files[name] = [files[name], {os:3,attrs:0o100755 << 16}]
      }
      const url = URL.createObjectURL(new Blob([fflate.zipSync(files)],{type:'application/zip'}))
      const link = document.createElement('a')
      link.href = url
      link.download = 'WiiU-Presence-personnalise.zip'
      document.body.append(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(url),60000)
      message.textContent = 'Décompresse le ZIP et lance WiiU Presence. Dans Aroma, saisis l’IP du PC affichée dans le terminal et le port ' + port + '.'
    } catch {
      message.textContent = 'Téléchargement impossible. Réessaie ou utilise le pack standard ci-dessous.'
    } finally { button.disabled = false }
  }
})()
