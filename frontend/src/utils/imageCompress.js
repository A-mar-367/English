export function compressImageFile(file, maxSide = 1600, quality = 0.8) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const img = new Image()
      img.onload = () => {
        let w = img.width
        let h = img.height
        if (Math.max(w, h) > maxSide) {
          const ratio = maxSide / Math.max(w, h)
          w = Math.max(1, Math.round(w * ratio))
          h = Math.max(1, Math.round(h * ratio))
        }
        const canvas = document.createElement('canvas')
        canvas.width = w
        canvas.height = h
        const ctx = canvas.getContext('2d')
        ctx.fillStyle = '#ffffff'
        ctx.fillRect(0, 0, w, h)
        ctx.drawImage(img, 0, 0, w, h)
        const dataUrl = canvas.toDataURL('image/jpeg', quality)
        canvas.toBlob(
          (blob) => {
            if (!blob) {
              reject(new Error('图片压缩失败'))
              return
            }
            resolve({
              blob,
              dataUrl,
              origKB: Math.max(1, Math.round(file.size / 1024)),
              compressedKB: Math.max(1, Math.round(blob.size / 1024)),
              width: w,
              height: h
            })
          },
          'image/jpeg',
          quality
        )
      }
      img.onerror = () => reject(new Error('图片解码失败'))
      img.src = reader.result
    }
    reader.onerror = () => reject(new Error('图片读取失败'))
    reader.readAsDataURL(file)
  })
}

export function buildSimulatedHandwrittenPhoto() {
  const c = document.createElement('canvas')
  c.width = 640
  c.height = 420
  const ctx = c.getContext('2d')

  ctx.fillStyle = '#fbfcfe'
  ctx.fillRect(0, 0, c.width, c.height)
  ctx.strokeStyle = '#d9e3f2'
  ctx.lineWidth = 1
  for (let y = 64; y < c.height; y += 46) {
    ctx.beginPath()
    ctx.moveTo(24, y)
    ctx.lineTo(c.width - 24, y)
    ctx.stroke()
  }
  ctx.strokeStyle = '#f1c0c0'
  ctx.beginPath()
  ctx.moveTo(76, 20)
  ctx.lineTo(76, c.height - 20)
  ctx.stroke()

  ctx.fillStyle = '#5a677d'
  ctx.font = '16px sans-serif'
  ctx.fillText('专升本阅读 B 篇手抄生词（草稿纸实拍模拟样本）', 92, 46)

  const lines = [
    { txt: '1. amibgous   模棱两可 p23', tilt: -0.015 },
    { txt: '2. accomodate  容纳（双c双m）', tilt: 0.012 },
    { txt: '3. resilient   有韧性的', tilt: -0.008 },
    { txt: '4. pragmatic   务实的', tilt: 0.01 },
    { txt: '5. scrutinze   仔细审视', tilt: -0.014 },
    { txt: '6. threshold   门槛 / 临界值', tilt: 0.006 }
  ]
  ctx.fillStyle = '#1e2a4a'
  ctx.font = 'italic 25px Georgia, serif'
  lines.forEach((line, idx) => {
    ctx.save()
    ctx.translate(92, 102 + idx * 46)
    ctx.rotate(line.tilt)
    ctx.fillText(line.txt, 0, 0)
    ctx.restore()
  })

  return c.toDataURL('image/jpeg', 0.82)
}
