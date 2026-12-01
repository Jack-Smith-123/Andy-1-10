# MARGARET-1
Независимый модуль навигации (чат Квен). Ядро Oliver-2 не трогаем.
Контракт: margaret.map.read(im,p) -> dict(para,corners,player{uv},exits,reds,shore,water)
margaret.nav.Nav(p).feed(t_ms,pos,reds,exits) -> {click:(dx,dy)|None,state}
