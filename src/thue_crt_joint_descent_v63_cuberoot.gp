compact_embed(a,r,zk)={
  if(type(a)=="t_COL",return(sum(j=1,#a,a[j]*subst(lift(zk[j]),x,r))));
  if(type(a)=="t_POLMOD",a=lift(a));
  if(type(a)=="t_POL" || type(a)=="t_RFRAC",return(subst(a,x,r)));
  return(a);
};
eltmod_compact(a,r,l,zk)={
  if(type(a)=="t_MAT",return(factorback(vector(#a[,1],j,eltmod_compact(a[j,1],r,l,zk)^a[j,2]))));
  if(type(a)=="t_COL",return(sum(j=1,#a,Mod(a[j],l)*zk[j])));
  if(type(a)=="t_POLMOD",a=lift(a));
  if(type(a)=="t_POL",return(subst(apply(z->Mod(z,l),a),x,Mod(r,l))));
  return(Mod(lift(a),l));
};
compact_round(x,dir)=x*(1+dir/10^10);
compact_thue_prec()={
  my(dr=1,d=3.0,p);
  p=floor((5.83+(dr+4)*5+log(factorial(dr+3))+(dr+3)*log(dr+2)+(dr+3)*log(d)+log(log(2*d*(dr+2)))+(dr+1))/10)*32+32;
  return(max(floor(2.2*p),precision(1.0)));
};
compact_thueinit(d,force=0)={
  my(oldprec,prec,workprec,b,ind,S,X,U,zk,ro,logmat,matfu,alh,h,m,A,intm,eps2,nia,p1,eps3,eps5,c1,c2,gpmin,x0,lh,tnf,csts);
  if(d<2 || ispower(d,3),return(thueinit(x^3-d,0)));
  prec=compact_thue_prec();workprec=prec+128;oldprec=default(realprecision);
  default(realprecision,ceil(workprec*log(2)/log(10))+2);
  b=bnfinit(x^3-d,1);ind=floor(b.reg*5);
  if(ind<=1 || (!force && (b.no!=1 || b.reg<=2000)),
    default(realprecision,oldprec);return(thueinit(x^3-d,0)));
  S=b[8][3];if(type(S)=="t_INT",default(realprecision,oldprec);return(thueinit(x^3-d,0)));
  X=S[1];U=S[2];if(matsize(U)[2]!=1,default(realprecision,oldprec);return(thueinit(x^3-d,0)));
  zk=b.nf.zk;ro=polroots(x^3-d);
  logmat=matrix(3,1);
  for(i=1,3,
    for(k=1,#X,
      if(U[k,1],
        z=compact_embed(X[k],ro[i],zk);if(z==0,error("zero compact unit factor"));
        logmat[i,1]+=U[k,1]*log(z)
      )
    )
  );
  matfu=matrix(3,1,i,j,exp(logmat[i,j]));
  h=sum(i=1,3,if(real(logmat[i,1])>0,real(logmat[i,1]),0))/3;
  alh=[2*h]~;
  m=abs(matfu[1,1]);A=matid(1);A[1,1]=1/log(m);
  intm=abs(A[1,1]*log(m)-1);eps2=intm+2.0^(-prec);nia=abs(A[1,1]);
  p1=nia*2^prec+eps2;if(exponent(p1)<-2,error("compact matrix precision"));
  eps3=2*nia*(nia*2^(-prec)+eps2);if(eps3,eps3=compact_round(eps3,1));eps5=eps3;
  c1=compact_round(4/abs(3*ro[1]^2),1);c1=precision(c1,oldprec);
  c2=0;for(i=1,2,for(j=i+1,3,c2=max(c2,abs(ro[i]-ro[j]))));
  c2=precision(compact_round(c2,-1),oldprec);
  gpmin=abs(3*ro[2]^2);x0=sqrtn(4/(gpmin*vecmax(abs(imag(ro)))),3);
  lh=log(prod(i=1,3,if(abs(ro[i])>1,abs(ro[i]),1)))/3;
  csts=[c1,c2,lh,x0,eps5,prec,ind,[]];
  tnf=[[x^3-d,1,1],b,ro,alh,matfu,A,csts];
  default(realprecision,oldprec);
  return(tnf);
};
compact_run_probe()={
  my(d,force,t,tnf,baseline,a,b,D);
  d=eval(getenv("N"));force=eval(getenv("COMPACTFORCE"));
  t=getwalltime();tnf=compact_thueinit(d,force);
  print("COMPACT_INIT_PROBE d=",d," force=",force," h=",tnf[2].no," reg=",tnf[2].reg," ind=",tnf[7][7]," ms=",getwalltime()-t);
  if(eval(getenv("COMPACTCOMPARE")),
    baseline=thueinit(x^3-d,0);
    for(D=1,50,
      a=Set(thue(tnf,D));b=Set(thue(baseline,D));
      if(a!=b,error("compact Thue mismatch D=",D," ",a," ",b))
    );
    print("COMPACT_THUE_SMALL_D_SOLUTIONS_OK")
  );
};
if(eval(getenv("COMPACT_PROBE")),compact_run_probe());

default(parisizemax,8000000000);
eltmod(a,r,l)={
  if(type(a)=="t_MAT",
    return(factorback(vector(#a[,1],j,eltmod(a[j,1],r,l)^a[j,2]))));
  if(type(a)=="t_COL",return(sum(j=1,#a,Mod(a[j],l)*zkmod[j])));
  if(type(a)=="t_POLMOD",a=lift(a));
  if(type(a)=="t_POL",return(subst(apply(z->Mod(z,l),a),x,Mod(r,l))));
  return(Mod(lift(a),l));
};
splitdata(d,m,lim,num)={
  my(out=[],l,rr,er,mu,ords,L,j,z,S,X,U,fu,zkmod);
  S=bnf[8][3];
  if(type(S)=="t_INT",
    fu=bnf.fu[1],
    X=S[1];U=S[2];fu=matrix(#X,2,j,k,if(k==1,X[j],U[j,1]))
  );
  forprime(l=7,lim,
    if(d%l==0||m%l==0||l==3,next);
    rr=polrootsmod(x^3-d,l);
    if(#rr!=3,next);
    er=iferr(vector(3,i,
      zkmod=vector(#bnf.zk,z,eltmod(lift(bnf.zk[z]),lift(rr[i]),l));
      eltmod_compact(fu,lift(rr[i]),l,zkmod)),E,
      if(errname(E)=="e_INV",[],error(E)));
    if(#er==0,next);
    ords=[];valid=1;
    for(i=1,3,
      if(er[i]==0,valid=0;break);
      z=er[i];j=1;
      while(z!=1&&j<=l+1,z*=er[i];j++);
      if(z!=1,valid=0;break);
      ords=concat(ords,j)
    );
    if(!valid,next);
    L=lcm(ords);
    out=concat(out,[[l,rr,er,L]]);
    if(#out>=num,return(out));
  );
  return(out);
};
crt_possible(groups)={
  my(rr=[[0,1]],new,a,m,b,l,g,c,j,ord);
  ord=vecsort(vector(#groups,i,i),z->#groups[z][1]);
  for(jj=1,#groups,
    j=ord[jj];new=[];l=groups[j][2];
    for(u=1,#rr,
      [a,m]=rr[u];
      for(v=1,#groups[j][1],
        b=groups[j][1][v];g=gcd(m,l);
        if((a-b)%g!=0,next);
        if(jj==#groups,return(1));
        c=lift(chinese(Mod(a,m),Mod(b,l)));
        new=concat(new,[[c,lcm(m,l)]]);
      )
    );
    if(#new==0,return(0));
    rr=new;
  );
  return(0);
};
ne_filter_crt(n,D,h,ne,sd,m)={
  my(keep=[],l,rr,er,L,mur,gam,q,p,bs,b,i,failed);
  for(j=1,#ne,
    groups=[];failed=0;
    for(s=1,#sd,
      [l,rr,er,L]=sd[s];
      if(D%l==0||m%l==0,next);
      mur=iferr(vector(3,i,
        zkmod=vector(#bnf.zk,z,eltmod(lift(bnf.zk[z]),lift(rr[i]),l));
        eltmod(ne[j],lift(rr[i]),l)),E,[]);
      if(#mur==0,next);
      bs=[];
      for(b=0,L-1,
        gam=mur;
        q=(gam[1]-gam[2])/(rr[2]-rr[1]);
        p=gam[1]+q*rr[1];
        if(gam[3]==p-q*rr[3] && (D%l!=0 || q!=0) && (issquare(q*h/m) || issquare(-q*h/m)),bs=concat(bs,b));
        for(i=1,3,mur[i]*=er[i]);
      );
      if(#bs==0,failed=1;break);
      groups=concat(groups,[[bs,L]]);
    );
    if(failed,next);
    if(#groups<2,keep=concat(keep,[ne[j]]);next);
    if(crt_possible(groups),keep=concat(keep,[ne[j]]));
  );
  return(keep);
};
expandnorm(ne)={
  my(out=[],a,w);
  for(j=1,#ne,
    if(type(ne[j])=="t_MAT",
      a=ne[j];
      w=factorback(matrix(#a[,1],2,u,v,
        if(v==1,nfbasistoalg(bnf,a[u,1]),a[u,2])));
      out=concat(out,[lift(w)]),
      out=concat(out,[ne[j]])
    )
  );
  return(out);
};
ideal_canonical_reps(ne,D)={
  my(nf=bnf.nf,ids,ideals=[],reps=[],algebraic,ideal,pr,z,nz,key,hit,out=[]);
  if(#ne==0,return(ne));
  algebraic=expandnorm(ne);
  ids=ideallist(nf,-D,4);
  for(i=1,#ids,
    ideal=idealfactorback(nf,ids[i]);
    if(idealnorm(nf,ideal)!=D,error("ideal norm mismatch"));
    pr=bnfisprincipal(bnf,ideal,0);
    if(pr!=0,next);
    pr=bnfisprincipal(bnf,ideal,5);
    if(pr[1]!=0,error("principal class changed"));
    if(type(pr[2])=="t_MAT",z=nffactorback(nf,pr[2]),z=nfbasistoalg(nf,pr[2]));
    z=lift(z);nz=nfeltnorm(nf,z);
    if(abs(nz)!=D,error("generator norm mismatch"));
    if(nz<0,z=-z);
    if(nfeltnorm(nf,z)!=D,error("signed generator norm mismatch"));
    ideals=concat(ideals,[idealhnf(nf,ideal)]);
    reps=concat(reps,[z])
  );
  if(#Set(vector(#ne,i,idealhnf(nf,algebraic[i])))!=#ne,error("duplicate norm ideals"));
  for(i=1,#ne,
    key=idealhnf(nf,algebraic[i]);hit=0;
    for(j=1,#ideals,if(key==ideals[j],hit=reps[j];break));
    if(hit==0,error("norm representative ideal coverage"));
    out=concat(out,[hit])
  );
  print("IDEAL_CANONICAL_REPS D=",D," ideals=",#ids," principal=",#reps," kept=",#out);
  return(out);
};
primitive_reps(ne,D)={
  my(out=[],z,r);
  if(getenv("IDEALREPS")!=0&&eval(getenv("IDEALREPS"))>0&&D<=eval(getenv("IDEALREPSMAX")),ne=ideal_canonical_reps(ne,D));
  if(bnf.nf.zk!=[1,x,x^2],print("GENERAL_BASIS_RATIONAL_PRIMITIVE_FILTER zk=",bnf.nf.zk));
  if(getenv("PRIMITIVEFILTER")!=0&&eval(getenv("PRIMITIVEFILTER"))==0,return(ne));
  for(i=1,#ne,
    z=ne[i];r=0;
    if(type(z)=="t_POLMOD",z=lift(z));
    if(type(z)=="t_INT",r=z,
      if(type(z)=="t_POL"&&poldegree(z)<=0,r=polcoeff(z,0)));
    if(r!=0,
      if(type(r)!="t_INT"||r^3!=D,error("unexpected rational norm representative"));
      if(abs(r)>1,
        if(eval(getenv("PRIMITIVETRACE")),print("NONPRIMITIVE_RATIONAL_REP ",r," D=",D));
        next
      )
    );
    out=concat(out,[z])
  );
  return(out);
};
modcache=vector(730);
possiblem(D,h,n,m)={
  my(q3,cubes,squares,target,q,x);
  if(modcache[m]==0,
    cubes=vector(m);squares=vector(m);
    for(x=0,m-1,cubes[x^3%m+1]=1;squares[x^2%m+1]=1);
    modcache[m]=[cubes,squares]
  );
  cubes=modcache[m][1];squares=modcache[m][2];
  for(q=0,m-1,
    if(gcd(q,gcd(m,D))>1,next);
    if(!squares[q*h%m+1],next);
    q3=q^3%m;
    target=(n*q3+D)%m;
    if(cubes[target+1],return(1));
  );
  return(0);
};
possibleunit(D,h,n,m)={
  for(q=1,m-1,
    if(gcd(q,m)>1,next);
    if(!issquare(Mod(q*h,m)),next);
    for(p=0,m-1,if((p^3-n*q^3-D)%m==0,return(1)));
  );
  return(0);
};
stronglocal(D,h,n,fa)={
  my(r,a,d,H,h0);
  for(j=1,#fa[,1],
    r=fa[j,1];a=valuation(n,r);d=valuation(D,r);
    if(d==0 && r>53 && (a==0 || ispower(Mod(D,r),3)),next);
    if(d==0 && r<=53 && ispower(Mod(D,r),3),next);
    H=valuation(h,r);
    if(H%2,return(0));
    h0=h/r^H;
    if(d>0 && a>0,
      if(d<a && d%3!=0,return(0));
      if(d>a && a%3!=0,return(0));
    );
    if(r==2,
      if(!possibleunit(D,h0,n,8),return(0)),
      if(r<=53,if(!possibleunit(D,h0,n,r),return(0)));
    );
  );
  return(1);
};
cube_free_kernel(x)={
  my(f=factor(x));
  for(j=1,#f[,1],if(f[j,2]>2,return(0)));
  return(1);
};
cube_descent_local(g,a,b,delta)={
  my(A,off,C,B,fa,l,M,U,ok,mods=[3,4,5,7,8,9,11,13,16,17,19,23,25,27,31,37,49]);
  if(delta%2==0,A=g*a;off=3*delta/2;C=3*delta^2/4;B=g*b,
    A=2*g*a;off=3*delta;C=3*delta^2;B=4*g*b);
  fa=factor(B);
  for(j=1,#fa[,1],
    l=fa[j,1];
    if(l>2 && C%l!=0 && kronecker(-C,l)==-1,return(1));
    if(l>2 && l<=10000,
      ok=0;
      for(r=0,l-1,
        U=(A*r^3+off)%l;
        if((U^2+C)%l==0,ok=1;break)
      );
      if(!ok,print("DESCENT_PRIME_FACTOR_EXCLUDED l=",l);return(1))
    );
  );
  for(j=1,#mods,
    M=mods[j];ok=0;
    for(r=0,M-1,
      U=(A*r^3+off)%M;
      for(s=0,M-1,if((U^2+C-B*s^3)%M==0,ok=1;break));
      if(ok,break)
    );
    if(!ok,return(1));
  );
  return(0);
};
cube_descent_joint_local(N,m,g,a,b,c,delta)={
  my(h,A,off,C,B,M,U,ok,mods=[9,13,19,31,37]);
  h=N*(N^2-1)/delta^3;
  if(denominator(h)!=1,error("joint descent h must be integral"));
  if(delta%2==0,A=g*a;off=3*delta/2;C=3*delta^2/4;B=g*b,
    A=2*g*a;off=3*delta;C=3*delta^2;B=4*g*b);
  for(j=1,#mods,
    M=mods[j];ok=0;
    for(r=0,M-1,
      U=(A*r^3+off)%M;
      for(s=0,M-1,
        if((U^2+C-B*s^3)%M==0 && issquare(Mod(m*c*r*s*h,M)),ok=1;break)
      );
      if(ok,break)
    );
    if(!ok,print("DESCENT_JOINT_LOCAL_EXCLUDED modulus=",M);return(1))
  );
  return(0);
};
mordell_cache_k=[];
mordell_cache_e=[];
mordell_cache_r=[];
mordell_cache_t=[];
cube_mordell_data(B,C)={
  my(K,E,R,T);
  K=B^2*C;
  for(j=1,#mordell_cache_k,if(mordell_cache_k[j]==K,return([mordell_cache_e[j],mordell_cache_r[j],mordell_cache_t[j]])));
  E=ellinit([0,0,0,0,-K]);R=ellrank(E);T=elltors(E);
  mordell_cache_k=concat(mordell_cache_k,[K]);
  mordell_cache_e=concat(mordell_cache_e,[E]);
  mordell_cache_r=concat(mordell_cache_r,[R]);
  mordell_cache_t=concat(mordell_cache_t,[T]);
  return([E,R,T]);
};
cube_mordell_points(E,T)={
  my(G=T[3],O=T[2]);
  if(T[1]==1,return([]));
  if(#G==1,return(vector(T[1],i,ellpow(E,G[1],i-1))));
  if(#G==2,return(vector(T[1],i,elladd(E,ellpow(E,G[1],(i-1)%O[1]),ellpow(E,G[2],(i-1)\O[1])))));
  return(-1);
};
mordell_integral_table(K)={
  if(K==48,return([[4,-4],[4,4],[28,-148],[28,148]]));
  if(K==147,return([[7,-14],[7,14],[91,-868],[91,868]]));
  if(K==2352,return([[28,-140],[28,140]]));
  if(K==4563,return([[39,-234],[39,234]]));
  if(K==64827,return([[147,-1764],[147,1764]]));
  if(K==21168,return([[28,-28],[28,28],[57,-405],[57,405],[84,-756],[84,756],[1708,-70588],[1708,70588]]));
  if(K==25947,return([[31,-62],[31,62]]));
  if(K==73008,return([[52,-260],[52,260]]));
  if(K==155952,return([[57,-171],[57,171],[76,-532],[76,532],[156,-1908],[156,1908],[228,-3420],[228,3420],[372,-7164],[372,7164],[1236,-43452],[1236,43452],[5092,-363356],[5092,363356]]));
  if(K==1607472,return([[732,-19764],[732,19764]]));
  if(K==75,return(-1));
  if(K==363,return(-1));
  if(K==521667,return(-1));
  if(K==1058065200,return(-1));
  if(K==8112,return([[52,-364],[52,364]]));
  if(K==529200,return([[84,-252],[84,252],[1596,-63756],[1596,63756]]));
  if(K==300,return(-1));
  if(K==5292,return([[21,-63],[21,63]]));
  if(K==124848,return([[84,-684],[84,684]]));
  if(K==243,return([[7,-10],[7,10]]));
  if(K==121203,return(-1));
  if(K==1005723,return([[579,-13896],[579,13896]]));
  if(K==59862267,return(-1));
  if(K==5483457027,return(-1));
  if(K==293907,return(-1));
  if(K==3984495408,return(-1));
  if(K==109191267,return(-1));
  if(K==41381388,return(-1));
  if(K==8993016003,return(-1));
  if(K==17328,return([[28,-68],[28,68]]));
  if(K==1083,return([[19,-76],[19,76]]));
  if(K==867,return(-1));
  if(K==972,return([[13,-35],[13,35]]));
  if(K==1452,return(-1));
  if(K==1587,return(-1));
  if(K==1875,return(-1));
  if(K==2028,return([[13,-13],[13,13]]));
  if(K==2523,return(-1));
  if(K==2700,return([[21,-81],[21,81]]));
  if(K==3267,return(-1));
  if(K==3468,return(-1));
  if(K==3675,return(-1));
  if(K==4800,return(-1));
  if(K==5043,return(-1));
  if(K==6075,return([[19,-28],[19,28],[31,-154],[31,154]]));
  if(K==6348,return(-1));
  if(K==6627,return(-1));
  if(K==7500,return(-1));
  if(K==7803,return(-1));
  if(K==8427,return(-1));
  if(K==10092,return(-1));
  if(K==10443,return(-1));
  if(K==11907,return([[43,-260],[43,260]]));
  if(K==12675,return(-1));
  if(K==14700,return(-1));
  if(K==15123,return(-1));
  if(K==15552,return([[28,-80],[28,80]]));
  if(K==16428,return([[37,-185],[37,185]]));
  if(K==16875,return(-1));
  if(K==17787,return(-1));
  if(K==19200,return(-1));
  if(K==20172,return(-1));
  if(K==22707,return(-1));
  if(K==23232,return(-1));
  if(K==23763,return(-1));
  if(K==26508,return(-1));
  if(K==27075,return(-1));
  if(K==30603,return(-1));
  if(K==31212,return(-1));
  if(K==33075,return([[39,-162],[39,162]]));
  if(K==33708,return(-1));
  if(K==34347,return(-1));
  if(K==36300,return(-1));
  if(K==38307,return(-1));
  if(K==39675,return(-1));
  if(K==41067,return(-1));
  if(K==42483,return(-1));
  if(K==13467,return([[67,-536],[67,536]]));
  if(K==286443,return(-1));
  if(K==415152,return([[217,-3131],[217,3131]]));
  if(K==665523,return([[1099,-36424],[1099,36424]]));
  if(K==798768,return([[129,-1161],[129,1161]]));
  if(K==1037232,return([[196,-2548],[196,2548]]));
  if(K==1202067,return(-1));
  if(K==1939248,return(-1));
  if(K==2162403,return([[283,-4528],[283,4528]]));
  if(K==2696112,return([[316,-5372],[316,5372]]));
  if(K==3577392,return([[156,-468],[156,468],[196,-1988],[196,1988],[273,-4095],[273,4095],[532,-12124],[532,12124],[1036,-33292],[1036,33292],[1092,-36036],[1092,36036],[5772,-438516],[5772,438516],[1530516,-1893462948],[1530516,1893462948]]));
  if(K==13872,return([[52,-356],[52,356],[76,-652],[76,652],[1636,-66172],[1636,66172]]));
  if(K==401868,return(-1));
  if(K==433200,return([[76,-76],[76,76],[12844,-1455628],[12844,1455628]]));
  if(K==591408,return([[84,-36],[84,36],[148,-1628],[148,1628],[444,-9324],[444,9324],[777,-21645],[777,21645],[7428,-640188],[7428,640188],[86268,-25338132],[86268,25338132]]));
  if(K==1415907,return(-1));
  if(K==2312652,return(-1));
  if(K==4064688,return([[388,-7372],[388,7372]]));
  if(K==4583088,return(-1));
  if(K==224571312,return([[721,-12257],[721,12257],[1236,-40788],[1236,40788],[3108,-172620],[3108,172620],[8652,-804636],[8652,804636]]));
  if(K==49923,return([[43,-172],[43,172],[5719,-432494],[5719,432494]]));
  if(K==2544723,return(-1));
  if(K==3066363,return(-1));
  if(K==4516587,return(-1));
  if(K==4922883,return([[183,-1098],[183,1098],[427,-8540],[427,8540],[1659,-67536],[1659,67536],[16023,-2028222],[16023,2028222],[55083,-12927852],[55083,12927852]]));
  if(K==5787963,return(-1));
  if(K==6723027,return(-1));
  if(K==6967728,return([[804,-22644],[804,22644],[1524,-59436],[1524,59436],[3937,-247015],[3937,247015],[10668,-1101852],[10668,1101852]]));
  if(K==8346672,return([[556,-12788],[556,12788]]));
  if(K==118803,return([[199,-2786],[199,2786]]));
  if(K==93141552,return(-1));
  if(K==747003,return(-1));
  if(K==8803107,return(-1));
  if(K==231018144136443,return(-1));
  if(K==15093185416914276,return(-1));
  if(K==181118225002971312,return(-1));
  if(K==20719152,return([[292,-2044],[292,2044]]));
  if(K==1294947,return(-1));
  if(K==634800,return(-1));
  if(K==20342448,return([[273,-63],[273,63],[372,-5580],[372,5580],[868,-25172],[868,25172],[2604,-132804],[2604,132804],[4809,-333459],[4809,333459]]));
  if(K==470448,return([[97,-665],[97,665]]));
  if(K==1169817154203,return(-1));
  if(K==111747,return(-1));
  if(K==16091568,return(-1));
  if(K==1787952,return(-1));
  if(K==2793675,return(-1));
  if(K==206719803,return(-1));
  if(K==199692,return([[301,-5203],[301,5203]]));
  if(K==1858107,return([[787,-22036],[787,22036]]));
  if(K==16722963,return(-1));
  if(K==22654512,return([[2977,-162361],[2977,162361]]));
  if(K==90222768,return([[457,-2285],[457,2285]]));
  if(K==528199083,return(-1));
  if(K==974269323,return(-1));
  if(K==1622943243,return(-1));
  if(K==4506315147,return(-1));
  if(K==4632762627,return(-1));
  if(K==28015549488,return(-1));
  if(K==29351344707,return(-1));
  if(K==30970118448,return(-1));
  if(K==35438591907,return(-1));
  if(K==270016200243,return(-1));
  if(K==1166795516208,return(-1));
  if(K==37619081239347,return(-1));
  if(K==942676089955227,return(-1));
  if(K==15073935692135472,return(-1));
  if(K==9948123,return(-1));
  if(K==1094544603,return([[1508979,-1853637444],[1508979,1853637444]]));
  if(K==3268924835643,return(-1));
  if(K==15121376131594032,return([[116920596,-1264260381948],[116920596,1264260381948]]));
  if(K==7641648,return([[228,-2052],[228,2052],[988,-30932],[988,30932]]));
  if(K==38944827,return([[3603,-216180],[3603,216180]]));
  if(K==10648368,return(-1));
  if(K==123418188,return([[1069,-33139],[1069,33139]]));
  if(K==158907852,return(-1));
  if(K==8203536061488,return(-1));
  if(K==948007697053563,return(-1));
  if(K==378948932247610800,return(-1));
  if(K==11163123,return(-1));
  if(K==411091308,return(-1));
  if(K==5679099243,return(-1));
  if(K==11587121712,return(-1));
  if(K==4366521375408,return(-1));
  if(K==29786423882121648,return(-1));
  if(K==534252,return([[1477,-56759],[1477,56759]]));
  if(K==627274800,return([[964,-16388],[964,16388]]));
  if(K==3294977643,return(-1));
  if(K==16848010800,return(-1));
  if(K==85417537932,return(-1));
  if(K==219653597232,return(-1));
  if(K==105634824959907,return(-1));
  if(K==388444923,return(-1));
  if(K==500701683,return(-1));
  if(K==704199123,return(-1));
  if(K==437851683,return(-1));
  if(K==1202281083,return(-1));
  if(K==3756483,return(-1));
  if(K==11796867,return(-1));
  if(K==58423707,return([[1471,-55898],[1471,55898]]));
  if(K==76568112,return(-1));
  if(K==88846092,return([[35373,-6652845],[35373,6652845]]));
  if(K==100885203,return(-1));
  if(K==661033008,return(-1));
  if(K==1614163248,return(-1));
  if(K==1946621187,return([[1911,-70938],[1911,70938],[8491,-781172],[8491,781172],[286167,-153083826],[286167,153083826],[352983,-209715570],[352983,209715570]]));
  if(K==6272601228,return(-1));
  if(K==7858177200,return(-1));
  if(K==9224772912,return(-1));
  if(K==200943189747,return(-1));
  if(K==201194828883,return(-1));
  if(K==2122791754032,return(-1));
  if(K==3309636044763,return(-1));
  if(K==38341896450003,return(-1));
  if(K==956689883508987,return(-1));
  if(K==31827,return([[103,-1030],[103,1030]]));
  if(K==9850032,return(-1));
  if(K==14506803,return(-1));
  if(K==19142028,return(-1));
  if(K==34598448,return(-1));
  if(K==47330352,return([[3972,-250236],[3972,250236]]));
  if(K==90519147,return(-1));
  if(K==220386123,return(-1));
  if(K==1309426992,return(-1));
  if(K==6754792203,return(-1));
  if(K==7277278512,return([[7036,-583988],[7036,583988]]));
  if(K==15259199283,return(-1));
  if(K==23320259667,return(-1));
  if(K==36110827107,return(-1));
  if(K==65495506608,return([[12313,-1342117],[12313,1342117],[33852,-6223140],[33852,6223140]]));
  if(K==7079546977200,return(-1));
  if(K==16002146751408,return(-1));
  if(K==18287883,return(-1));
  if(K==58185648,return(-1));
  if(K==425401392,return([[83356,-24066068],[83356,24066068]]));
  if(K==1092597168,return([[1468,-45508],[1468,45508]]));
  if(K==3828612528,return([[1612,-18980],[1612,18980],[4809,-327699],[4809,327699],[11908,-1297972],[11908,1297972],[35724,-6751836],[35724,6751836],[66612,-17191980],[66612,17191980]]));
  if(K==27959914800,return(-1));
  if(K==77766864048,return(-1));
  if(K==3051313566768,return([[365484,-220947444],[365484,220947444]]));
  if(K==12864389425200,return(-1));
  if(K==106977189160323,return(-1));
  if(K==515671992783792,return(-1));
  if(K==83873150052883632,return(-1));
  if(K==3201267,return(-1));
  if(K==537073200,return([[2676,-136476],[2676,136476]]));
  if(K==22802103372,return(-1));
  if(K==3283502885568,return(-1));
  if(K==29551525970112,return(-1));
  if(K==849072,return([[532,-12236],[532,12236]]));
  if(K==42322608,return([[1252,-43820],[1252,43820]]));
  if(K==159169968,return([[2428,-118972],[2428,118972]]));
  if(K==285714243,return(-1));
  if(K==1183258800,return(-1));
  if(K==2945082672,return([[1492,-19396],[1492,19396],[31332,-5545764],[31332,5545764]]));
  if(K==10589357232,return(-1));
  if(K==20097776403,return(-1));
  if(K==22978726083,return(-1));
  if(K==90015505200,return(-1));
  if(K==299879024688,return(-1));
  if(K==78782546151468,return(-1));
  if(K==695557909551792,return(-1));
  if(K==964017221761467,return(-1));
  if(K==42847905958801200,return(-1));
  if(K==386147609542810800,return(-1));
  if(K==52844427,return(-1));
  if(K==140849712,return(-1));
  if(K==217158192,return([[2836,-150308],[2836,150308]]));
  if(K==295278723,return(-1));
  if(K==1028526768,return(-1));
  if(K==2950160643,return(-1));
  if(K==34303357872,return([[8113,-706895],[8113,706895],[15276,-1878948],[15276,1878948],[39396,-7817292],[39396,7817292],[106932,-34966764],[106932,34966764]]));
  if(K==165926907,return([[1443,-53280],[1443,53280]]));
  if(K==403958448,return(-1));
  if(K==2404028592,return([[1348,-6740],[1348,6740],[2212,-91756],[2212,91756],[9436,-915292],[9436,915292]]));
  if(K==60795692208,return(-1));
  if(K==105792998832,return(-1));
  if(K==9234137034288,return(-1));
  if(K==53655251441328,return(-1));
  if(K==28145907,return(-1));
  if(K==49061808,return(-1));
  if(K==2417805963,return(-1));
  if(K==2760272667,return(-1));
  if(K==16992654363,return(-1));
  if(K==25036111827,return(-1));
  if(K==848369905200,return([[3297036,-5986672884],[3297036,5986672884]]));
  if(K==3361222293147,return(-1));
  if(K==4318639307163,return(-1));
  if(K==107985636477603,return(-1));
  if(K==107995356049923,return(-1));
  if(K==15555893427648432,return(-1));
  if(K==5386800,return(-1));
  if(K==1015569603,return(-1));
  if(K==125509834800,return(-1));
  if(K==170809922988,return(-1));
  if(K==1839703939947,return(-1));
  if(K==8768310050691603,return(-1));
  if(K==904525488,return(-1));
  if(K==5552935587,return(-1));
  if(K==5622851547,return(-1));
  if(K==6080671323,return(-1));
  if(K==768097155446277552,return(-1));
  if(K==67402800,return([[31521,-5596281],[31521,5596281]]));
  if(K==2750453523,return([[30279,-5268546],[30279,5268546]]));
  if(K==6980352433200,return(-1));
  if(K==30708097153200,return(-1));
  if(K==453648627,return(-1));
  if(K==2510661123,return(-1));
  if(K==29868145200,return([[19956,-2813796],[19956,2813796]]));
  if(K==252432257328,return([[12612,-1324260],[12612,1324260]]));
  if(K==385721637552,return([[784274556,-21963532361508],[784274556,21963532361508]]));
  if(K==464167947312,return([[8652,-428364],[8652,428364]]));
  if(K==3402847532187,return([[1065027,-1099107864],[1065027,1099107864]]));
  if(K==988282854959643,return(-1));
  if(K==1315450800,return(-1));
  if(K==304540819632,return([[45516,-9694908],[45516,9694908],[59332,-14441644],[59332,14441644],[2947161,-5059478907],[2947161,5059478907]]));
  if(K==9433012619952,return(-1));
  if(K==140479947,return(-1));
  if(K==2741195952,return(-1));
  if(K==355384368,return(-1));
  if(K==997436596212027,return(-1));
  if(K==2046919923,return(-1));
  if(K==7300938672,return(-1));
  if(K==8795692827,return(-1));
  if(K==3455152376283,return(-1));
  if(K==188237223243,return(-1));
  if(K==3570083704368,return(-1));
  if(K==19054647515952,return(-1));
  if(K==111023595183843,return([[2027803,-2887591472],[2027803,2887591472]]));
  if(K==1699605612,return(-1));
  if(K==25332970347,return(-1));
  if(K==75077923248,return(-1));
  if(K==1782268427952,return(-1));
  if(K==869171482800,return(-1));
  if(K==674730027,return(-1));
  if(K==2158419987,return(-1));
  if(K==7289684554032,return(-1));
  if(K==12280743082800,return(-1));
  if(K==14546412,return([[1101,-36333],[1101,36333]]));
  if(K==1616268,return([[1105648789,-36764256872849],[1105648789,36764256872849]]));
  if(K==81212337072,return(-1));
  return([]);
};
cube_descent_mordell(n,g,a,b,c,delta)={
  my(A,off,C,B,K,data,R,points,P,X,Y,s,U,N,r,r0,p,q);
  if(delta%2==0,A=g*a;off=3*delta/2;C=3*delta^2/4;B=g*b,
    A=2*g*a;off=3*delta;C=3*delta^2;B=4*g*b);
  K=B^2*C;
  points=mordell_integral_table(K);
  if(points==-1,
    points=[];print("MORDELL_INTEGRAL_TABLE K=",K," points=0"),
    if(#points,
      print("MORDELL_INTEGRAL_TABLE K=",K," points=",#points),
      if(K>10^12 && eval(getenv("DESCENTBIGRANK"))<=0,return(0));
      data=iferr(if(K>10^12,alarm(eval(getenv("DESCENTBIGRANK")),cube_mordell_data(B,C)),cube_mordell_data(B,C)),ERR,[]);if(#data==0,return(0));
      R=data[2];
      if(eval(getenv("DESCENTTRACE")),print("DESCENT_MORDELL_DATA K=",K," rank_data=",R));
      if(R[1]!=0 || R[2]!=0,return(0));
      points=cube_mordell_points(data[1],data[3]);if(points==-1,return(0))
    )
  );
  for(i=1,#points,
    P=points[i];if(#P!=2,next);[X,Y]=P;
    if(denominator(X)!=1 || denominator(Y)!=1 || X%B!=0 || Y%B!=0,next);
    s=X/B;U=Y/B;if(s<=0,next);
    N=U-off;if(N<=0 || N%A!=0,next);
    r=N/A;if(!ispower(r,3,&r0),next);
    p=delta+g*a*r;q=c*r0*s;
    if(p^3-n*q^3==delta^3,
      print("CUBE_DESCENT_TORSION_SURVIVOR n=",n," delta=",delta," g=",g," a=",a," b=",b," r=",r," s=",s);
      return(0))
  );
  return(1);
};
reduced_coprime(c,delta,m)={
  my(fa,l);
  fa=factor(abs(delta));
  for(j=1,#fa[,1],
    l=fa[j,1];
    if(valuation(c,l)>valuation(m,l),return(0));
  );
  return(1);
};
cube_descent_filter(n,delta,m=1,odd_n=-1,joint_original_n=0)={
  my(gs,ds,g,a,b,num,c,B,total=0,left=[],tested=0,maxpairs,maxcases,trace,t0);
  if(n<3 || !cube_free_kernel(n),return(0));
  if(odd_n<0,odd_n=n%2);
  maxpairs=eval(getenv("DESCENTPAIRS"));if(maxpairs<=0,maxpairs=200000);
  maxcases=eval(getenv("DESCENTCASES"));if(maxcases<=0,maxcases=20000);
  trace=eval(getenv("DESCENTTRACE"));
  gs=divisors(3*delta^2);
  for(jg=1,#gs,
    g=gs[jg];if(odd_n && g%2==0,next);ds=divisors(n*g^2);
    for(ia=1,#ds,
      a=ds[ia];if(!cube_free_kernel(a),next);
      for(ib=1,#ds,
        b=ds[ib];tested++;
        if(tested>maxpairs,print("CUBE_DESCENT_DEFER n=",n," delta=",delta," tested=",tested);return(0));
        if(gcd(a,b)!=1 || !cube_free_kernel(b),next);
        num=g^2*a*b;if(num%n!=0,next);
        c=num/n;if(!ispower(c,3,&c),next);
        if(!reduced_coprime(c,delta,m),next);
        total++;if(total>maxcases,print("CUBE_DESCENT_DEFER n=",n," delta=",delta," cases=",total);return(0));
        t0=getwalltime();
        if(trace,print("DESCENT_CASE_BEGIN n=",n," delta=",delta," g=",g," a=",a," b=",b," c=",c));
        if(cube_descent_local(g,a,b,delta),
          if(trace,print("DESCENT_LOCAL_EXCLUDED ms=",getwalltime()-t0));next);
        if(joint_original_n>0 && cube_descent_joint_local(joint_original_n,m,g,a,b,c,delta),
          if(trace,print("DESCENT_JOINT_LOCAL_EXCLUDED ms=",getwalltime()-t0));next);
        if(trace,print("DESCENT_MORDELL_BEGIN ms=",getwalltime()-t0));
        if(cube_descent_mordell(n,g,a,b,c,delta),
          if(trace,print("DESCENT_MORDELL_EXCLUDED ms=",getwalltime()-t0));next);
        if(trace,print("DESCENT_CASE_UNRESOLVED ms=",getwalltime()-t0));
        left=concat(left,[[g,a,b,c]])
      )
    )
  );
  print("CUBE_DESCENT n=",n," delta=",delta," cases=",total," unresolved=",left);
  return(total>0 && #left==0);
};
mods=[4,8,16,32,64,27,5,7,9,11,13,17,19,23,29,31,37,41,43,47,53];
inverted_data(n,D)={
  my(fd,s=1,delta=1,R,A,B,T=1,fb,E,C);
  fd=factor(D);
  for(j=1,#fd[,1],s*=fd[j,1]^(fd[j,2]%3);delta*=fd[j,1]^(fd[j,2]\3));
  if(n%s,return([]));
  R=if(s>1,factorback(factor(s)[,1]),1);
  A=R^3/s;B=n/s;fb=factor(B);
  for(j=1,#fb[,1],T*=fb[j,1]^((fb[j,2]+2)\3));
  E=(T^3/B)*delta^3;C=A*T^3/B;
  if(E>=D,return([]));
  return([R,T,C,E]);
};
inverted_cache=[];
inverted_field(C)={
  my(tnf);
  for(j=1,#inverted_cache,if(inverted_cache[j][1]==C,return(inverted_cache[j][2])));
  tnf=thueinit(x^3-C,1);
  inverted_cache=concat(inverted_cache,[[C,tnf]]);
  return(tnf);
};
inverted_descent(C,E)={
  my(fc,d0=1,m0=1,e,delta,ok);
  if(!ispower(E,3,&delta),return(0));
  fc=factor(C);
  for(j=1,#fc[,1],e=fc[j,2];d0*=fc[j,1]^(e%3);m0*=fc[j,1]^(e\3));
  ok=cube_descent_filter(d0,-delta,m0,0);
  if(ok,print("INVERTED_DESCENT_OK C=",C," d0=",d0," m0=",m0," delta=",-delta));
  return(ok);
};
inverted_solutions(n,D,R,T,E,m,itnf)={
  my(raw,out=[],p,q);
  raw=thue(itnf,-E);
  for(j=1,#raw,
    if(raw[j][1]%T,next);
    q=raw[j][1]/T;p=R*raw[j][2];
    if(p^3-n*q^3!=D,error("INVERTED_MAPPING_MISMATCH"));
    out=concat(out,[[p,q*m]])
  );
  print("INVERTED_THUE n=",n," D=",D," E=",E," solutions=",#raw," valid=",#out);
  return(out);
};
compact_prime_info(b)={
  my(nf=b.nf,S,X,U,fu,nbp,out,p,LP,A,V,PR,m,a,u,ok);
  S=b[8][3];X=S[1];U=S[2];fu=matrix(#X,2,j,k,if(k==1,X[j],U[j,1]));
  nbp=if(exponent(b.reg)<20,1,2);out=[];p=2147483659;
  while(#out<nbp,
    LP=idealprimedec(nf,p);
    if(#LP>=3,
      A=Vecsmall([0,0,0,p]);V=vector(3);PR=vector(3);ok=1;
      for(i=1,3,
        m=nfmodprinit(nf,LP[i]);
        a=nfmodprlift(nf,nfmodpr(nf,x,m),m);
        u=iferr(nfmodprlift(nf,nfmodpr(nf,fu,m),m),E,
          if(errname(E)=="e_INV",[],error(errname(E))));
        if(u==[],ok=0;break);
        A[i]=a;V[i]=Vecsmall([u]);PR[i]=[0,m[2],m[3]]~
      );
      if(ok,A[4]=p;out=concat(out,[[A,V,PR]]))
    );
    p=nextprime(p+1)
  );
  return(out);
};

unit_cert_workers=eval(getenv("UNITCERTWORKERS"));if(unit_cert_workers==0,unit_cert_workers=4);
unit_cert_library=getenv("UNITCERTLIB");if(unit_cert_library==0 || unit_cert_library=="",unit_cert_library="./build/pari_unit_certify_parallel/dc7602808d78aac810c33bb8da0f62f982b5288ea8f5513f24932d8ba4bcafd2/libpari_unit_certify_parallel.so");
iferr(install("bnfcertify0","iGL"),E,error("bnfcertify0 install failed"));
iferr(install("pari_unit_certify_parallel","iGL","pari_unit_certify_parallel",unit_cert_library),E,error("parallel unit certification install failed"));
class_cert_workers=eval(getenv("CLASSCERTWORKERS"));if(class_cert_workers==0,class_cert_workers=4);
class_cert_library=getenv("CLASSCERTLIB");if(class_cert_library==0 || class_cert_library=="",class_cert_library="./build/pari_cubic_class_certify_parallel/858844584d0749ff94dfa5f80133e6dc6d84bef7e3d9a4c2973ff0ccfd1a0e4f/libpari_cubic_class_certify_parallel.so");
iferr(install("pari_cubic_class_certify_parallel","iGL","pari_cubic_class_certify_parallel",class_cert_library),E,error("parallel class certification install failed"));
compact_prime_needed=0;
compact_thueinit_strict(d)={
  my(tnf,pre);
  compact_prime_needed=0;
  pre=bnfinit(x^3-d,1);
  if(pre.no!=1 && pre.reg>2000,
    tnf=compact_thueinit(d,1);
    compact_prime_needed=1,
    tnf=compact_thueinit(d,0)
  );
  return(tnf);
};
cached_d=0;cached_tnf=0;
checkn(n)={
  my(A,fa,tnf,ds,D,h,ok,sols,bad=0,p,q,g,X,k,y,curmods,base=0,strong=0,nb=0,na=0,ni=0,sd=0,ne,nf,threshold,num,profile,p0,d,m,fn,e,lim,cubelim,delta,idata,itnf,iok);
  profile=eval(getenv("PROFILE"));p0=getwalltime();
  if(n<1,error("n must be positive"));
  cubelim=eval(getenv("CUBELIMIT"));if(cubelim==0,cubelim=1000000);
  if(ispower(n,3),
    if(n<=cubelim,print("SEARCH_OK ",n," cube"),print("SEARCH_UNRESOLVED ",n," cube_requires_independent_scan"));return);
  A=n*(n^2-1);fa=factor(A);
  d=1;m=1;fn=factor(n);
  for(j=1,#fn[,1],e=fn[j,2];d*=fn[j,1]^(e%3);m*=fn[j,1]^(e\3));
  if(profile,print("REDUCED ",n," d=",d," m=",m));
  if(profile,print("STAGE factor ",n," ",getwalltime()-p0));
  num=eval(getenv("NUMSPLIT"));if(num==0,num=6);lim=eval(getenv("SPLITLIM"));if(lim==0,lim=1000);
  ds=divisors(fa);if(eval(getenv("DLIST"))!=0,ds=eval(getenv("DLIST")));curmods=mods;threshold=eval(getenv("NESELECT"));
  if(threshold==0,threshold=4);
  if(#ds>=512,curmods=concat(curmods,[49,343,729]));
  for(i=1,#ds,
    D=ds[i];
    if(D==1 && !issquare(n),next);
    if(n%2==0&&valuation(D,2)!=valuation(n,2),next);
    if(n%2==1&&D%2==0&&valuation(D,2)>valuation(n^2-1,2)-2,next);
    h=A/D;if(h==1,if(profile,print("H1_EXCLUDED n=",n," D=",D));next);ok=1;
    for(j=1,#curmods,if(!possiblem(D,h,n,curmods[j]),ok=0;break));
    if(!ok,next);
    base++;
    if(!stronglocal(D,h,n,fa),next);
    strong++;
    if(ispower(D,3,&delta) && cube_descent_filter(d,delta,m,n%2,n),next);
    sols=[];iok=0;idata=[];
    if(!eval(getenv("COUNTONLY")) && !eval(getenv("NOINVERT")),idata=inverted_data(n,D));
    if(#idata,
      iferr(
        if(!eval(getenv("NOINVERTEDCUBEDESCENT")) && inverted_descent(idata[3],idata[4]),
          iok=1,
          if(eval(getenv("INVERTEDTHUELIMIT"))>0,
            sols=alarm(eval(getenv("INVERTEDTHUELIMIT")),
              itnf=inverted_field(idata[3]);
              inverted_solutions(n,D,idata[1],idata[2],idata[4],m,itnf)
            );
            if(type(sols)=="t_ERROR",
              print("INVERTED_FALLBACK n=",n," D=",D," ",sols);sols=[];iok=0,
              iok=1
            ),
            itnf=inverted_field(idata[3]);
            sols=inverted_solutions(n,D,idata[1],idata[2],idata[4],m,itnf);iok=1
          )
        ),
      E,
        if(errname(E)=="e_USER",
          bad=1;print("THUE_ERROR n=",n," D=",D," inverted ",errname(E)," ",Vec(E)),
          print("INVERTED_FALLBACK n=",n," D=",D," ",errname(E));iok=0;sols=[]
        )
      );
      if(iok,ni++),
      if(d!=cached_d,cached_tnf=compact_thueinit_strict(d);
    if(cached_tnf[2].reg>2000,
      if(cached_tnf[2].no==1,
        print("CERTIFICATION_SKIPPED_CLASS1_FAST d=",d," reg=",cached_tnf[2].reg),
        print("CERTIFICATION_LARGE_REG_BEGIN d=",d," reg=",cached_tnf[2].reg)));
    certstart=getwalltime();certok=if(cached_tnf[2].no==1&&cached_tnf[2].reg>2000,0,
      if(cached_tnf[2].reg<=2000,
        iferr(alarm(5,bnfcertify(cached_tnf[2])),E,0),
        if(unit_cert_workers>1,
          iferr(pari_cubic_class_certify_parallel(cached_tnf[2],class_cert_workers)&&pari_unit_certify_parallel(cached_tnf[2],unit_cert_workers),E,0),
          iferr(bnfcertify(cached_tnf[2]),E,0))));
    if(certok==1,
      if(compact_prime_needed,cached_tnf[7][8]=compact_prime_info(cached_tnf[2]);compact_prime_needed=0);cached_tnf[7][7]=1;
      print("CERTIFIED_TNF_IND1 d=",d," h=",cached_tnf[2].no," reg=",cached_tnf[2].reg," cert_ms=",getwalltime()-certstart);
      if(cached_tnf[2].no==1 || cached_tnf[2].reg/0.2<=1.5,
        print("UNCONDITIONAL_FAST_FIELD d=",d," h=",cached_tnf[2].no," reg=",cached_tnf[2].reg)),
      if(cached_tnf[2].no==1 || cached_tnf[2].reg/0.2<=1.5,
        print("UNCONDITIONAL_FAST_FIELD d=",d," h=",cached_tnf[2].no," reg=",cached_tnf[2].reg),
        print("CERTIFIED_FIELD_FALLBACK d=",d);cached_tnf=thueinit(x^3-d,1)));
    cached_d=d);
      tnf=cached_tnf;bnf=tnf[2];
      if(profile,print("STAGE number_field ",n," ",getwalltime()-p0));
      if(sd==0,sd=splitdata(d,m,lim,num));
      if(profile,print("STAGE splitdata ",n," ",getwalltime()-p0));
      ne=bnfisintnorm(bnf,D,1);nb+=#ne;
      if(#ne>=threshold,nf=ne_filter_crt(n,D,h,ne,sd,m),nf=ne);nf=primitive_reps(nf,D);na+=#nf;
      if(profile && #nf>0,print("KEPT n=",n," D=",D," h=",h," ne=",#ne," keep=",#nf," ms=",getwalltime()-p0));
      if(eval(getenv("COUNTONLY")),next);
      if(#ne<threshold || #nf>0,
        if(profile,print("THUE_BEGIN ",n," D=",D," ne=",#ne," keep=",#nf," ms=",getwalltime()-p0));
        iferr(sols=thue(tnf,D,expandnorm(nf)),E,
        bad=1;print("THUE_ERROR n=",n," D=",D," ",errname(E)," ",Vec(E))))
    );
    for(j=1,#sols,
      p=sols[j][1];z=sols[j][2];
      if(z%m!=0,next);q=z/m;
      if(p<=0||q<=0||gcd(p,q)!=1||!issquare(q*h),next);
      g=sqrtint(q*h);X=q*g;
      if(X<=n||(X-n+1)%2||(p*g)%2,next);
      k=(X-n+1)/2;y=p*g/2;
      print("SOLUTION ",n," ",k," ",y," D=",D," p=",p," q=",q);
    );
  );
  if(bad,
    print("SEARCH_UNRESOLVED ",n),
    if(eval(getenv("COUNTONLY")),
      print("FILTER_OK ",n," base=",base," strong=",strong," ne=",nb," after=",na," time=",gettime()),
      if(eval(getenv("DLIST"))!=0,
        print("PARTIAL_OK ",n," D_values=",ds," base=",base," strong=",strong," ne=",nb," after=",na," inverted=",ni," time=",gettime()),
        print("SEARCH_OK ",n," base=",base," strong=",strong," ne=",nb," after=",na," inverted=",ni," time=",gettime()))));
};
nlist=eval(getenv("NLIST"));
if(nlist==0,nlist=[eval(getenv("NMIN"))..eval(getenv("NMAX"))]);
for(i=1,#nlist,n=nlist[i];iferr(checkn(n),E,print("N_ERROR ",n," ",errname(E)," ",Vec(E))));
print("CHUNK_FINISHED ",eval(getenv("NMIN"))," ",eval(getenv("NMAX")));
