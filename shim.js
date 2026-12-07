/* Stand-in for the InterActual ActiveX object, backed by the local player. */
(function () {
  var TOKEN = "__TOKEN__";
  var st = {PlayState: 0, TitleNumber: 0, ChapterNumber: 0, Domain: 1};
  function send(name, args) {
    var x = new XMLHttpRequest();
    x.open("POST", "/_ia/call", false);
    x.setRequestHeader("X-IA", TOKEN);
    x.send(JSON.stringify({name: name, args: args}));
    try { var r = JSON.parse(x.responseText); if (r.state) st = r.state; } catch (e) {}
    return true;
  }
  var ia = {DiscDirectory: "/"};
  ["Play","Pause","Stop","PlayTitle","PlayChapter","PlayTime","NextPG","PrevPG","Rewind",
   "FastForward","FullScreen","ShowControls","HideControls","ShowContextMenu",
   "SubscribeToEvent","Launch"].forEach(function (n) {
    ia[n] = function () { return send(n, [].slice.call(arguments)); };
  });
  ["PlayState","TitleNumber","ChapterNumber","Domain"].forEach(function (n) {
    Object.defineProperty(ia, n, {get: function () { return st[n]; }});
  });
  window.InterActual = ia;
  if (!navigator.systemLanguage) {
    try { Object.defineProperty(navigator, "systemLanguage", {get: function () { return navigator.language; }}); } catch (e) {}
  }
  if (__EVENTS__) {
    var last = {};
    setInterval(function () {
      var x = new XMLHttpRequest();
      x.open("GET", "/_ia/state");
      x.setRequestHeader("X-IA", TOKEN);
      x.onload = function () {
        st = JSON.parse(x.responseText);
        if (typeof EventHandler !== "function") return;
        [[13,"Domain"],[1,"TitleNumber"],[2,"ChapterNumber"],[10,"PlayState"]].forEach(function (p) {
          if (last[p[1]] !== st[p[1]]) { last[p[1]] = st[p[1]]; EventHandler(p[0], st[p[1]]); }
        });
        if (st.PlayState === 1) EventHandler(4, st.Elapsed, st.Total);
      };
      x.send();
    }, 500);
  }
})();
