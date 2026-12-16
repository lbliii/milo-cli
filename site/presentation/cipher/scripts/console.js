// Output examples from the greet command in /product/commands/.
// Keep the command and its sample output readable without JavaScript.
(() => {
  const motion = window.PlumeMotion;
  if (!motion?.choreograph || window.miloConsoleRegistered) return;

  const channels = [
    ["01 / TERMINAL", "$ python app.py greet --name Ada\n\nHello, Ada!"],
    ["02 / MCP INPUT", '{"name": "Ada",\n "loud": true}\n\nHELLO, ADA!'],
    ["03 / DISCOVERY", "$ python app.py --llms-txt\n\n- **greet**: Return a greeting"],
  ];
  motion.choreograph("milo-console", {
    duration: 760,
    clips: [
      {name: "tune", end: .25, clip: {
        tracks: [{target: "receiver", frames: [
          {opacity: .46, transform: "translateY(4px)"},
          {opacity: 1, transform: "translateY(0)"}
        ]}, {target: "signal", frames: [
          {clipPath: "inset(0 100% 0 0)", opacity: .4},
          {clipPath: "inset(0 0% 0 0)", opacity: 1}
        ]}]
      }},
      {name: "print", at: .25, clip: {
        tracks: [{target: "ticket", easing: "steps(12, end)", frames: [
          {transform: "translateY(-100%)"}, {transform: "translateY(0%)"}
        ]}]
      }}
    ],
    setup({root: rack, clock, signal}) {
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
      scope.replaceChildren(trace);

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

      const needle = dial.querySelector("path");
      const tuneEnd = clock.resolve("tune.end");
      let angle = -51, start = angle, target = angle;
      clock.seek(1);
      clock.subscribe(p => {
        // A rapid switch continues from the angle currently on the dial.
        const t = Math.min(1, p / tuneEnd);
        angle = target + (start - target) * (1 - t) ** 3;
        needle.style.transform = "rotate(" + angle + "deg)";
      });

      function replay(from = 0) {
        if (clock.replay) return clock.replay(from);
        if (!motion.canMove(rack)) return clock.seek(1);
        clock.seek(from);
        clock.play();
      }
      function select(index, initial = false) {
        const [label, output] = channels[index];
        rack.dataset.channel = String(index);
        keys.forEach((key, i) => key.setAttribute("aria-pressed", String(i === index)));
        dial.setAttribute("aria-label", "Output " + keys[index].textContent + ". Select next channel");
        rack.querySelector("#channel").textContent = label;
        tape.querySelector("#ticket").textContent = label.replace(" / ", "   ");
        tape.querySelector("#signal").textContent = output;
        drawSignal(index);
        start = angle;
        target = (index - 1) * 51;
        if (initial) clock.seek(1);
        else replay();
      }
      function step(direction) {
        select((Number(rack.dataset.channel) + direction + keys.length) % keys.length);
      }
      dial.addEventListener("keydown", event => {
        if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
        event.preventDefault();
        step(event.key === "ArrowRight" ? 1 : -1);
      }, {signal});
      dial.addEventListener("click", () => step(1), {signal});
      keys.forEach((key, i) => key.addEventListener("click", () => select(i), {signal}));
      rack.querySelector('[data-action="feed"]').addEventListener("click", () => {
        // Reprint the current result without changing the selected channel.
        start = target;
        replay("print.start");
      }, {signal});
      select(Number(rack.dataset.channel), true);
      rack.setAttribute("data-active", "");
      const buttons = rack.querySelectorAll("button");
      buttons.forEach(button => { button.disabled = false; });
      return () => {
        rack.removeAttribute("data-active");
        buttons.forEach(button => { button.disabled = true; });
      };
    }
  });
  window.miloConsoleRegistered = true;
})();
