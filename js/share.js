"use strict";
/* Share each evidence card using a dedicated static URL with claim-specific metadata.
   Native share sheets on mobile; clipboard or a manual-copy prompt elsewhere. */
document.querySelectorAll(".claim .share-claim").forEach(button=>{
  button.addEventListener("click",async()=>{
    const card=button.closest(".claim");
    const path=card.dataset.claimNumber?"claim/"+card.dataset.claimNumber+"/":"claim-previews/"+card.id+".html";
    const url=new URL(path,"https://ukimmigration.info/").toString();
    const label=card.querySelector("h1, h3")?.textContent?.trim()||"UK migration evidence";
    if(navigator.share){
      try{await navigator.share({title:"UK Migration in Context",text:label,url});return;}
      catch(error){if(error?.name==="AbortError")return;}
    }
    try{
      await navigator.clipboard.writeText(url);
      const text=button.querySelector("span");
      text.textContent="Link copied!";
      window.setTimeout(()=>{text.textContent="Share this claim";},2200);
    }catch(error){
      window.prompt("Copy this link:",url);
    }
  });
});



/* Combined topic and verdict filters; keep stable links. */
const claimCards=[...document.querySelectorAll(".claims .claim")];
const topicButtons=[...document.querySelectorAll("[data-topic-filter]")];
const verdictButtons=[...document.querySelectorAll("[data-claim-filter]")];
const filterStatus=document.getElementById("claim-filter-status");
const topicValues=["all","migration","small-boats"];
const verdictValues=["all","supported","contradicted","uncertain"];
const requestedTopic=new URLSearchParams(location.search).get("topic");
let topic=topicValues.includes(requestedTopic)?requestedTopic:"all";
let verdict="all";
const matchesTopic=(card,t)=>t==="all"||card.dataset.topic===t;
const matchesVerdict=(card,v)=>v==="all"||card.querySelector(".verdict").classList.contains(v);
function renderFilters(){
 let visible=0;
 claimCards.forEach(card=>{card.hidden=!(matchesTopic(card,topic)&&matchesVerdict(card,verdict));if(!card.hidden)visible++;});
 topicButtons.forEach(b=>{let active=b.dataset.topicFilter===topic;b.classList.toggle("is-active",active);b.setAttribute("aria-pressed",String(active));b.querySelector(".filter-count").textContent="("+claimCards.filter(c=>matchesTopic(c,b.dataset.topicFilter)).length+")";});
 verdictButtons.forEach(b=>{let active=b.dataset.claimFilter===verdict;b.classList.toggle("is-active",active);b.setAttribute("aria-pressed",String(active));b.querySelector(".filter-count").textContent="("+claimCards.filter(c=>matchesTopic(c,topic)&&matchesVerdict(c,b.dataset.claimFilter)).length+")";});
 if(filterStatus)filterStatus.textContent=visible?"Showing "+visible+" of "+claimCards.length+" claims.":"No claims match these filters.";
}
topicButtons.forEach(b=>b.addEventListener("click",()=>{topic=b.dataset.topicFilter;const url=new URL(location.href);if(topic==="all")url.searchParams.delete("topic");else url.searchParams.set("topic",topic);url.hash="";history.replaceState(null,"",url);renderFilters();}));
verdictButtons.forEach(b=>b.addEventListener("click",()=>{verdict=b.dataset.claimFilter;renderFilters();}));
function revealLinkedClaim(){
 let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}
 const target=document.getElementById(id);
 if(!target?.classList.contains("claim"))return;
 if(!matchesTopic(target,topic))topic=target.dataset.topic||"all";
 if(!matchesVerdict(target,verdict))verdict="all";
 renderFilters();target.scrollIntoView({block:"start"});
}
renderFilters();window.addEventListener("hashchange",revealLinkedClaim);revealLinkedClaim();
