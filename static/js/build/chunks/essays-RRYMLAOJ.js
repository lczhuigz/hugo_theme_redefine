function c(){let t=document.querySelectorAll("[data-essay-date]");t.length&&t.forEach(e=>{let a=e.getAttribute("data-date"),n=config.language||"en",o=moment(a).locale(n).calendar();e.textContent=o})}export{c as default};
//# sourceMappingURL=essays-RRYMLAOJ.js.map
