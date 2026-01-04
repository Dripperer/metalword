const postits = document.querySelectorAll(".postit");

postits.forEach(p => {
  p.addEventListener("dragend", e => {
    p.style.left = e.pageX + "px";
    p.style.top = e.pageY + "px";
  });
});

function save() {
  const data = {
    text: document.querySelector(".paper").innerText
  };

  fetch("/save", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(data)
  });
}
