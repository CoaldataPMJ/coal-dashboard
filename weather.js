(() => {
  'use strict';
  const node = (tag, className, text) => {
    const e = document.createElement(tag); if (className) e.className = className;
    if (text != null) e.textContent = text; return e;
  };
  const svgNode = (tag, attrs, text) => {
    const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    Object.entries(attrs).forEach(([k,v]) => e.setAttribute(k,v));
    if (text != null) e.textContent = text; return e;
  };
  const fmt = value => typeof value === 'number' ? value.toFixed(1) : '—';
  const signed = value => `${value > 0 ? '+' : ''}${fmt(value)}`;
  window.renderWeatherDashboard = (root, data) => {
    root.replaceChildren();
    root.append(node('h2', '', '气温预测'));
    if (!data?.regions?.length) { root.append(node('p','','暂无天气预测数据')); return; }
    root.append(node('p', 'weather-intro', `${data.period} · 气权HDD（取暖度日），单位：${data.unit}。数值越大代表越冷、取暖需求越高；2026年为预测值。`));
    const grid = node('div','weather-grid');
    function chart(region, models) {
      const card = node('article','chart-card weather-card');
      card.append(node('h3','',`${region.name} · ${models ? '模型分歧' : (data.summaryOnly ? '同期均值与预测' : '历史同期与预测')}`));
      const legend = node('p','weather-legend', `常态 ${fmt(region.normal)}　｜　十年均值 ${fmt(region.tenYear)}　｜　${region.rank}`);
      card.append(legend);
      const wrap = node('div','weather-scroll');
      const svg=svgNode('svg',{viewBox:'0 0 660 310',role:'img','aria-label':`${region.name}14天取暖度日${models?'模型预测':'历史同期对比'}`});
      const items = models ? region.models : region.history.map(p=>({...p,name:String(p.year)}));
      const ymax=Math.ceil(Math.max(region.normal,region.tenYear,...items.map(p=>p.value))/50)*50;
      const left=48,bottom=267,top=22,w=592;
      const y=v=>bottom-(bottom-top)*v/ymax;
      for(let v=0;v<=ymax;v+=50){
        svg.append(svgNode('line',{x1:left,x2:left+w,y1:y(v),y2:y(v),stroke:'#e5eaed'}));
        svg.append(svgNode('text',{x:left-10,y:y(v)+4,'text-anchor':'end',fill:'#71818d'},String(v)));
      }
      const readout=node('div','weather-readout');
      const show=p=>{readout.textContent=models
        ? `${p.name}：${fmt(p.value)} 度日；较常态 ${signed(p.vsNormal)}，较十年均值 ${signed(p.vsTenYear)}，较上次预测 ${signed(p.revision)} 度日。`
        : `${p.name}${data.summaryOnly?'':p.forecast?'预测':'年同期'}：${fmt(p.value)} 度日；较常态 ${signed(p.value-region.normal)}，较十年均值 ${signed(p.value-region.tenYear)} 度日。`;};
      items.forEach((p,i)=>{
        const step=w/items.length,bw=Math.min(step*.65,66),x=left+step*(i+.5)-bw/2;
        const rect=svgNode('rect',{x,y:y(p.value),width:bw,height:bottom-y(p.value),rx:3,
          fill:p.forecast||/模型均值/.test(p.name)?'#ffb800':'#226d70',tabindex:'0',role:'img','aria-label':`${p.name} ${fmt(p.value)} 度日`});
        rect.append(svgNode('title',{},`${p.name}：${fmt(p.value)} 度日`));
        for(const event of ['pointerenter','focus','click']) rect.addEventListener(event,()=>show(p));
        svg.append(rect,svgNode('text',{x:x+bw/2,y:y(p.value)-6,'text-anchor':'middle',fill:'#172d3a'},fmt(p.value)),
          svgNode('text',{x:x+bw/2,y:bottom+23,'text-anchor':'middle',fill:'#526672'},p.name));
      });
      for(const [v,color] of [[region.normal,'#d16439'],[region.tenYear,'#387bb0']])
        svg.append(svgNode('line',{x1:left,x2:left+w,y1:y(v),y2:y(v),stroke:color,'stroke-dasharray':'6 4','pointer-events':'none'}));
      show(items[items.length-1]);wrap.append(svg);card.append(wrap,readout);return card;
    }
    for(const models of [false,true]) for(const region of data.regions) grid.append(chart(region,models));
    root.append(grid,node('p','weather-intro',`橙色虚线为2006—2020年常态，蓝色虚线为2016—2025年均值。修正口径为${data.revisionLabel || '较12月16日00z修正'}，正值为转冷。`));
  };
})();
