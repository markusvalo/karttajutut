```{=html}
<%
// Muut jutut sivupalkissa sisällysluettelon alla: kuukausittain, uusin ensin. Asetukset: posts/_metadata.yml.
// Kuva (sama nostokuva kuin etusivulla) vain uusimpiin, jotta pitkä lista ei hidasta sivua.
const KUVIA = 2;
const KUUKAUDET = ["Tammikuu", "Helmikuu", "Maaliskuu", "Huhtikuu", "Toukokuu", "Kesäkuu", "Heinäkuu", "Elokuu",
  "Syyskuu", "Lokakuu", "Marraskuu", "Joulukuu"];
const kuut = new Map();
items.forEach((juttu, i) => {
  if (!kuut.has(juttu.date)) kuut.set(juttu.date, []);
  // Quarto ei muunna .qmd-osoitetta, jossa on kyselyosa, joten linkki osoittaa jutun kansioon.
  const osoite = juttu.path.replace(/index\.\w+$/, "") + "?utm_campaign=juttulista";
  kuut.get(juttu.date).push({ osoite, otsikko: juttu.title, kuva: i < KUVIA && juttu.image });
});
%>
<nav class="juttulista" aria-labelledby="juttulista-otsikko">
<h2 id="juttulista-otsikko">Muut jutut</h2>
<% for (const [kuu, jutut] of kuut) { const [vuosi, nro] = kuu.split("-"); %>
<h3><%= KUUKAUDET[Number(nro) - 1] %> <%= vuosi %></h3>
<ul>
<% for (const juttu of jutut) { %>
<li><a href="<%- juttu.osoite %>">
<% if (juttu.kuva) { %><img src="<%- juttu.kuva %>" alt="" loading="lazy"><% } %>
<span><%= juttu.otsikko %></span></a></li>
<% } %>
</ul>
<% } %>
</nav>
```
