"use strict";
const $ = id => document.getElementById(id);
const fields = {
 products:{title:"Товари",desc:"Моделі одягу, розміри, ціни та залишки.",cols:{name:["Назва","text"],size:["Розмір",["XS","S","M","L","XL","XXL"]],price_uah:["Ціна, грн","number",1],stock:["Залишок","number",0]}},
 customers:{title:"Клієнти",desc:"Контактні дані покупців.",cols:{full_name:["Ім’я","text"],email:["Email","email"]}},
 orders:{title:"Замовлення",desc:"Клієнти, адреси та статуси замовлень.",cols:{customer_id:["ID клієнта","ref","customers"],status:["Статус",["New","Confirmed","Delivered","Cancelled"]],address:["Адреса","text"]}},
 order_items:{title:"Позиції замовлень",desc:"Товар, кількість і зафіксована ціна на момент продажу.",cols:{order_id:["ID замовлення","ref","orders"],product_id:["ID товару","ref","products"],quantity:["Кількість","number",1],unit_price_uah:["Ціна, грн","number",1]}},
 payments:{title:"Платежі",desc:"Облік оплат, без реального платіжного сервісу.",cols:{order_id:["ID замовлення","ref","orders"],amount_uah:["Сума, грн","number",1],method:["Спосіб",["Card","Cash"]],status:["Статус",["Pending","Paid","Failed","Refunded"]]}}
};
let token=sessionStorage.getItem("styleshop_token")||"", resource="products", page=1, total=0, editing=null, sequence=0;
function text(tag, value, cls) { const e=document.createElement(tag); e.textContent=value; if(cls)e.className=cls; return e; }
function notify(msg,error=false){$("message").textContent=msg;$("message").className=error?"error":"";}
function showLogin(){token="";sessionStorage.removeItem("styleshop_token");$("login-view").hidden=false;$("dashboard").hidden=true;$("logout").hidden=true;if($("editor").open)$("editor").close();}
async function api(path, options={}){
 const resp=await fetch("/api"+path,{...options,headers:{"Content-Type":"application/json",...(token?{Authorization:"Bearer "+token}:{})}});
 const data=await resp.json();
 if(!resp.ok){ if(resp.status===401 && path!=="/login")showLogin(); let msg=data.detail; if(Array.isArray(msg))msg=msg.map(e=>e.loc.at(-1)+": "+e.msg).join("; "); throw new Error(msg||"Помилка запиту"); }
 return data;
}
function action(label,fn,cls="outline"){const b=text("button",label,cls);b.type="button";b.addEventListener("click",fn);return b;}
function option(value,label=value){let o=text("option",label);o.value=value;return o;}
async function load(){
 const seq=++sequence, name=resource, conf=fields[name];
 const params=new URLSearchParams({q:$("search").value,page:String(page),limit:"5"});
 if(!$("status-wrap").hidden && $("status").value)params.set("status",$("status").value);
 try{
 const data=await api("/"+name+"?"+params);if(seq!==sequence)return;
 total=data.total;if(page>1 && data.items.length===0){page--;return load();}
 const tr=document.createElement("tr");["ID",...Object.values(conf.cols).map(x=>x[0]),"Дії"].forEach(v=>tr.append(text("th",v)));$("columns").replaceChildren(tr);$("rows").replaceChildren();
 if(!data.items.length){const r=document.createElement("tr"),c=text("td","Записів не знайдено");c.colSpan=Object.keys(conf.cols).length+2;r.append(c);$("rows").append(r);}
 for(const row of data.items){const tr=document.createElement("tr");[row.id,...Object.keys(conf.cols).map(k=>row[k])].forEach(v=>tr.append(text("td",v)));let td=document.createElement("td");td.append(action("Редагувати",()=>openEditor(row.id)),action("Видалити",()=>remove(row.id),"danger"));tr.append(td);$("rows").append(tr);}
 $("page-info").textContent=`Сторінка ${page} / ${Math.max(1,Math.ceil(total/5))} · записів: ${total}`;$("prev").disabled=page===1;$("next").disabled=page*5>=total;
 }catch(e){if(seq===sequence)notify(e.message,true);}
}
function switchTab(name){resource=name;page=1;$("search").value="";const conf=fields[name];$("section-title").textContent=conf.title;$("section-desc").textContent=conf.desc;$("status-wrap").hidden=!conf.cols.status;$("status").replaceChildren(option("","Усі статуси"));if(conf.cols.status)conf.cols.status[1].forEach(s=>$("status").append(option(s)));for(const b of $("tabs").children){b.classList.toggle("active",b.dataset.name===name);b.setAttribute("aria-current",b.dataset.name===name?"page":"false");}notify("");load();}
async function showDashboard(){ $("login-view").hidden=true;$("dashboard").hidden=false;$("logout").hidden=false;try {const h=await api("/health");$("database").textContent="БД: "+h.database;}catch(e){notify(e.message,true);}switchTab(resource);}
async function refRows(name){let result=[],p=1;while(true){const data=await api(`/${name}?page=${p}&limit=100`);result.push(...data.items);if(result.length>=data.total||!data.items.length)return result;p++;}}
async function openEditor(id=null){
 const name=resource;editing=id;$("editor-error").textContent="";$("fields").replaceChildren();$("editor-title").textContent=id?"Редагувати запис №"+id:"Новий запис";
 try {const row=id?await api(`/${name}/${id}`):{};for(const [key,[label,type,min]] of Object.entries(fields[name].cols)){
 const l=text("label",label);let input;
 if(Array.isArray(type)||type==="ref"){input=document.createElement("select");if(type==="ref"){input.append(option("","Оберіть запис"));const records=await refRows(min);records.forEach(r=>input.append(option(r.id,`#${r.id} — ${r.name?(r.name+" / "+r.size):r.full_name||r.status}`)));}else type.forEach(v=>input.append(option(v)));}
 else {input=document.createElement("input");input.type=type;if(type==="number"){input.min=min;input.max=100000000;input.step=1;}}
 input.name=key;input.required=true;if(row[key]!==undefined)input.value=row[key];l.append(input);$("fields").append(l);}
 $("editor").showModal();
 }catch(e){notify(e.message,true);}
}
async function remove(id){if(!confirm("Видалити запис №"+id+"?"))return;try{await api(`/${resource}/${id}`,{method:"DELETE"});notify("Запис видалено.");load();}catch(e){notify(e.message,true);}}
Object.entries(fields).forEach(([name,conf])=>{let b=action(conf.title,()=>switchTab(name));b.dataset.name=name;$("tabs").append(b);});
$("login-form").addEventListener("submit",async e=>{e.preventDefault();try{const data=await api("/login",{method:"POST",body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});token=data.access_token;sessionStorage.setItem("styleshop_token",token);await showDashboard();}catch(e){notify(e.message,true);}});
$("logout").addEventListener("click",async()=>{try{await api("/logout",{method:"POST"});}catch(e){}showLogin();notify("Ви вийшли із системи.");});
$("filters").addEventListener("submit",e=>{e.preventDefault();page=1;load();});$("reset").onclick=()=>{ $("search").value="";$("status").value="";page=1;load();};$("prev").onclick=()=>{page--;load();};$("next").onclick=()=>{page++;load();};$("add").onclick=()=>openEditor();$("close").onclick=$("cancel").onclick=()=>$("editor").close();
$("edit-form").addEventListener("submit",async e=>{e.preventDefault();const values=Object.fromEntries(new FormData(e.target));for(const [k,spec] of Object.entries(fields[resource].cols)){if(spec[1]==="number"||spec[1]==="ref")values[k]=Number(values[k]);}try{await api("/"+resource+(editing?"/"+editing:""),{method:editing?"PUT":"POST",body:JSON.stringify(values)});$("editor").close();notify("Зміни збережено.");load();}catch(e){$("editor-error").textContent=e.message;}});
if(token)showDashboard();
