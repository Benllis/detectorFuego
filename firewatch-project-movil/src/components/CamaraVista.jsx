import React, { useEffect, useRef, useState, useImperativeHandle, forwardRef } from 'react';

/** Redimensiona una imagen (blob/archivo) a JPEG con lado mayor `maximo`. */
export async function aJpeg(fuente, maximo, calidad) {
  const bmp = await createImageBitmap(fuente);
  const e = Math.min(1, maximo / Math.max(bmp.width, bmp.height));
  const c = document.createElement('canvas');
  c.width = Math.round(bmp.width * e); c.height = Math.round(bmp.height * e);
  c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((ok, fallo) => c.toBlob((b) => (b ? ok(b) : fallo(new Error('no se pudo crear la foto'))), 'image/jpeg', calidad));
}

/**
 * Vista en vivo de la cámara trasera con botón de disparo hecho por el padre (ref.capturar()).
 * Si el navegador/WebView no da acceso a la cámara, ofrece elegir la foto con el selector del sistema.
 * `onEstado('lista' | 'sin-camara' | 'iniciando')` avisa al padre.
 */
const CamaraVista = forwardRef(function CamaraVista({ guia = false, maximo = 1600, calidad = 0.85, onEstado }, ref) {
  const video = useRef(null);
  const flujo = useRef(null);
  const archivo = useRef(null);
  const [estado, setEstado] = useState('iniciando');
  const alCambiar = useRef(onEstado); alCambiar.current = onEstado;

  const poner = (e) => { setEstado(e); if (alCambiar.current) alCambiar.current(e); };

  useEffect(() => {
    let cancelado = false;
    (async () => {
      try {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) throw new Error('sin getUserMedia');
        const s = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' }, width: { ideal: 1920 } }, audio: false });
        if (cancelado) { s.getTracks().forEach((t) => t.stop()); return; }
        flujo.current = s;
        video.current.srcObject = s;
        await video.current.play();
        poner('lista');
      } catch { if (!cancelado) poner('sin-camara'); }
    })();
    return () => { cancelado = true; if (flujo.current) flujo.current.getTracks().forEach((t) => t.stop()); };
  }, []);

  useImperativeHandle(ref, () => ({
    async capturar() {
      const v = video.current;
      if (!v || !v.videoWidth) throw new Error('La cámara todavía no está lista.');
      const e = Math.min(1, maximo / Math.max(v.videoWidth, v.videoHeight));
      const c = document.createElement('canvas');
      c.width = Math.round(v.videoWidth * e); c.height = Math.round(v.videoHeight * e);
      c.getContext('2d').drawImage(v, 0, 0, c.width, c.height);
      return new Promise((ok, fallo) => c.toBlob((b) => (b ? ok(b) : fallo(new Error('No se pudo sacar la foto.'))), 'image/jpeg', calidad));
    },
    elegirArchivo() { if (archivo.current) archivo.current.click(); },
  }));

  const alElegir = async (ev) => {
    const f = ev.target.files && ev.target.files[0];
    ev.target.value = '';
    if (!f) return;
    try { const b = await aJpeg(f, maximo, calidad); if (alCambiar.current) alCambiar.current('archivo', b); } catch { /* imagen inválida */ }
  };

  return (
    <div className="camara">
      <video ref={video} playsInline muted style={{ display: estado === 'lista' ? 'block' : 'none' }} />
      {guia && estado === 'lista' && <div className="guia" aria-hidden="true" />}
      {estado === 'iniciando' && <div className="msg">Abriendo la cámara…</div>}
      {estado === 'sin-camara' && (
        <div className="msg">
          <div>
            No pude abrir la cámara (¿negaste el permiso?).<br />
            <button type="button" onClick={() => archivo.current && archivo.current.click()}
              style={{ marginTop: 12, padding: '10px 16px', borderRadius: 10, border: 0, background: '#fff', color: '#1b1f27', fontWeight: 600 }}>
              Sacar la foto con la cámara del teléfono
            </button>
          </div>
        </div>
      )}
      <input ref={archivo} type="file" accept="image/*" capture="environment" hidden onChange={alElegir} />
    </div>
  );
});

export default CamaraVista;
