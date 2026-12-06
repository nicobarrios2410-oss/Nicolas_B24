// Los mensajes de éxito e información se ocultan solos; los errores permanecen.
document.querySelectorAll(".mensaje--exito, .mensaje--info").forEach((el) => {
  setTimeout(() => { el.hidden = true; }, 5000);
});
