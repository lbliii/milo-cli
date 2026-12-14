// Output examples from the greet command in /product/commands/.
// Keep the command and its sample output readable without JavaScript.
(() => {
  const rack = document.querySelector(".cipher .rack");
  if (!rack || rack.hasAttribute("data-active")) return;

  const channels = [
    ["01 / TERMINAL", "$ python app.py greet --name Ada\n\nHello, Ada!"],
    ["02 / MCP INPUT", '{"name": "Ada",\n "loud": true}\n\nHELLO, ADA!'],
    ["03 / DISCOVERY", "$ python app.py --llms-txt\n\n- **greet**: Return a greeting"],
  ];
  const keys = [...rack.querySelectorAll(".line button")];
  const dial = rack.querySelector(".dial");
  const tape = rack.querySelector(".tape");
  const scope = rack.querySelector("#scope");
  const ns = "http://www.w3.org/2000/svg";
  const trace = document.createElementNS(ns, "svg");
  trace.setAttribute("viewBox", "0 0 500 116");
  trace.setAttribute("aria-hidden", "true");
  trace.setAttribute("fill", "none");
  trace.setAttribute("stroke", "currentColor");
  scope.append(trace);

  function drawSignal(channel) {
    const lines = [];
    for (let n = 0; n < 13; n++) {
      const path = document.createElementNS(ns, "path");
      let d = "";
      for (let i = 0; i <= 250; i++) {
        const x = i / 250;
        const amplitude = Math.sin(Math.PI * x) ** 2;
        const carrier = Math.sin(x * 26 + channel * 0.8);
        const wave = carrier * Math.cos(x * (4 + channel) * Math.PI + n * 0.085);
        const y = 58 + amplitude * (42 * wave + 13 * Math.sin(x * 36 + n * 0.075 + channel));
        d += (i ? "L" : "M") + i * 2 + " " + y.toFixed(1);
      }
      path.setAttribute("d", d);
      path.setAttribute("stroke-opacity", n ? "0.63" : "1");
      lines.push(path);
    }
    trace.replaceChildren(...lines);
  }
  function feed() {
    tape.classList.remove("feeding");
    void tape.offsetWidth;
    tape.classList.add("feeding");
  }
  function select(index) {
    const [label, output] = channels[index];
    rack.dataset.channel = String(index);
    keys.forEach((key, i) => key.setAttribute("aria-pressed", String(i === index)));
    dial.setAttribute("aria-label", "Output " + keys[index].textContent + ". Select next channel");
    rack.querySelector("#channel").textContent = label;
    tape.querySelector("#ticket").textContent = label.replace(" / ", "   ");
    tape.querySelector("#signal").textContent = output;
    drawSignal(index);
  }
  rack.addEventListener("click", (event) => {
    const button = event.target.closest("button");
    if (!button) return;
    if (button === dial) select((Number(rack.dataset.channel) + 1) % keys.length);
    else if (keys.includes(button)) select(keys.indexOf(button));
    else if (button.dataset.action !== "feed") return;
    feed();
  });
  select(0);
  rack.setAttribute("data-active", "");
  rack.querySelectorAll("button").forEach((button) => (button.disabled = false));
})();
