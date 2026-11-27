import React, { useState } from 'react';
import { IonPage, IonContent, IonHeader, IonToolbar, IonTitle, IonButtons, IonBackButton, IonButton, IonInput, IonSpinner } from '@ionic/react';
import { registro, login } from '../api.js';
import { rutValido, formatearRut } from '../rut.js';
import FotoCarnet from '../components/FotoCarnet.jsx';

export default function Registro() {
  const [f, setF] = useState({ nombre: '', correo: '', rut: '', clave: '', clave2: '' });
  const [frente, setFrente] = useState(null);
  const [dorso, setDorso] = useState(null);
  const [error, setError] = useState('');
  const [cargando, setCargando] = useState(false);
  const poner = (k) => (e) => setF((x) => ({ ...x, [k]: e.detail.value || '' }));

  const problema =
    f.nombre.trim().length < 3 ? 'Escribe un nombre de usuario (mínimo 3 letras).' :
    !/^\S+@\S+\.\S+$/.test(f.correo.trim()) ? 'Escribe un correo válido.' :
    !rutValido(f.rut) ? 'El RUT no es válido: revisa los números y el dígito verificador.' :
    f.clave.length < 8 ? 'La contraseña debe tener al menos 8 caracteres.' :
    f.clave !== f.clave2 ? 'Las contraseñas no coinciden.' :
    !frente || !dorso ? 'Falta sacar las dos fotos del carnet.' : '';

  const enviar = async (e) => {
    e.preventDefault();
    if (problema) { setError(problema); return; }
    setError(''); setCargando(true);
    try {
      await registro({ nombre: f.nombre.trim(), correo: f.correo.trim(), rut: f.rut, password: f.clave }, frente, dorso);
      setFrente(null); setDorso(null);          // las fotos no se conservan en el teléfono
      await login(f.nombre.trim(), f.clave);
    } catch (er) { setError(er.message); }
    finally { setCargando(false); }
  };

  return (
    <IonPage>
      <IonHeader><IonToolbar>
        <IonButtons slot="start"><IonBackButton defaultHref="/login" text="" /></IonButtons>
        <IonTitle>Crear cuenta</IonTitle>
      </IonToolbar></IonHeader>
      <IonContent>
        <form className="centrado" onSubmit={enviar}>
          <IonInput label="Nombre de usuario" labelPlacement="floating" fill="outline" value={f.nombre} onIonInput={poner('nombre')} autocomplete="username" />
          <IonInput label="Correo" labelPlacement="floating" fill="outline" type="email" value={f.correo} onIonInput={poner('correo')} style={{ marginTop: 12 }} autocomplete="email" />
          <IonInput label="RUT" labelPlacement="floating" fill="outline" inputmode="text" value={f.rut} placeholder="12.345.678-5"
            onIonInput={(e) => setF((x) => ({ ...x, rut: formatearRut(e.detail.value || '') }))} style={{ marginTop: 12 }} />
          <IonInput label="Contraseña (mínimo 8)" labelPlacement="floating" fill="outline" type="password" value={f.clave} onIonInput={poner('clave')} style={{ marginTop: 12 }} autocomplete="new-password" />
          <IonInput label="Repite la contraseña" labelPlacement="floating" fill="outline" type="password" value={f.clave2} onIonInput={poner('clave2')} style={{ marginTop: 12 }} autocomplete="new-password" />

          <h3 style={{ margin: '22px 0 4px' }}>Verifica tu carnet</h3>
          <p className="nota" style={{ marginTop: 0 }}>Sacamos dos fotos del carnet de identidad para comprobar tu RUT automáticamente. Se leen en el servidor, no se guardan y no las ve nadie.</p>
          <FotoCarnet etiqueta="Frente del carnet" ayuda="Donde sale tu RUN" blob={frente} onFoto={setFrente} />
          <FotoCarnet etiqueta="Dorso del carnet" ayuda="Con las 3 líneas de letras y signos <" blob={dorso} onFoto={setDorso} />

          {error && <div className="error" role="alert">{error}</div>}
          <IonButton expand="block" type="submit" disabled={cargando} style={{ marginTop: 16 }}>
            {cargando ? <><IonSpinner name="dots" />&nbsp;Verificando carnet…</> : 'Crear cuenta'}
          </IonButton>
        </form>
      </IonContent>
    </IonPage>
  );
}
