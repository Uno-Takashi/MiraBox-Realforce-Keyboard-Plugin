// Property inspector for the Realforce Keyboard Plugin.
// Binds every <select data-setting="name" data-default="value"> to the action's settings: a change is saved at
// once (setSettings with the whole settings object), and the plugin redraws the key or knob.
"use strict";

let socket = null;
let piUUID = null;
let settings = {};

function fill() {
  document.querySelectorAll("[data-setting]").forEach((el) => {
    const value = settings[el.dataset.setting];
    el.value = value === undefined || value === "" ? el.dataset.default : value;
  });
}

function send(message) {
  if (socket && socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(message));
}

function save(el) {
  settings[el.dataset.setting] = el.value;
  send({ event: "setSettings", context: piUUID, payload: settings });
}

// Stream Dock calls this when the property inspector opens.
// eslint-disable-next-line no-unused-vars
function connectElgatoStreamDeckSocket(port, uuid, registerEvent, appInfo, actionInfo) {
  piUUID = uuid;
  try {
    settings = JSON.parse(actionInfo).payload.settings || {};
  } catch (e) {
    settings = {};
  }
  fill();
  socket = new WebSocket("ws://127.0.0.1:" + port);
  socket.onopen = () => {
    send({ event: registerEvent, uuid: uuid });
    send({ event: "getSettings", context: uuid });
  };
  socket.onmessage = (message) => {
    const data = JSON.parse(message.data);
    if (data.event === "didReceiveSettings") {
      settings = (data.payload || {}).settings || {};
      fill();
    }
  };
}

document.addEventListener("change", (event) => {
  if (event.target.dataset && event.target.dataset.setting) save(event.target);
});
