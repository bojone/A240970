default(parisizemax,1000000000);
eltmod(a,r,l)={
  if(type(a)=="t_MAT",
    return(factorback(vector(#a[,1],j,eltmod(a[j,1],r,l)^a[j,2]))));
  if(type(a)=="t_COL",return(sum(j=1,#a,Mod(a[j],l)*zkmod[j])));
  if(type(a)=="t_POLMOD",a=lift(a));
  if(type(a)=="t_POL",return(subst(apply(z->Mod(z,l),a),x,Mod(r,l))));
  return(Mod(lift(a),l));
};
splitdata(d,m,lim,num)={
  my(out=[],l,rr,er,mu,ords,L,j,z);
  forprime(l=7,lim,
    if(d%l==0||m%l==0||l==3,next);
    rr=polrootsmod(x^3-d,l);
    if(#rr!=3,next);
    er=vector(3,i,eltmod(bnf.fu[1],lift(rr[i]),l));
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
cube_descent_mordell(n,g,a,b,c,delta)={
  my(A,off,C,B,K,data,R,points,P,X,Y,s,U,N,r,r0,p,q);
  if(delta%2==0,A=g*a;off=3*delta/2;C=3*delta^2/4;B=g*b,
    A=2*g*a;off=3*delta;C=3*delta^2;B=4*g*b);
  K=B^2*C;if(K>10^12,return(0));
  data=iferr(cube_mordell_data(B,C),ERR,[]);if(#data==0,return(0));
  R=data[2];
  if(eval(getenv("DESCENTTRACE")),print("DESCENT_MORDELL_DATA K=",K," rank_data=",R));
  if(R[1]!=0 || R[2]!=0,return(0));
  points=cube_mordell_points(data[1],data[3]);if(points==-1,return(0));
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
  fa=factor(delta);
  for(j=1,#fa[,1],
    l=fa[j,1];
    if(valuation(c,l)>valuation(m,l),return(0));
  );
  return(1);
};
cube_descent_filter(n,delta,m=1,odd_n=-1)={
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
cached_d=0;cached_tnf=0;
checkn(n)={
  my(A,fa,tnf,ds,D,h,ok,sols,bad=0,p,q,g,X,k,y,curmods,base=0,strong=0,nb=0,na=0,sd=0,ne,nf,threshold,num,profile,p0,d,m,fn,e,lim,cubelim);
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
    if(ispower(D,3,&delta) && cube_descent_filter(d,delta,m,n%2),next);
    if(d!=cached_d,cached_tnf=thueinit(x^3-d,1);cached_d=d);
    tnf=cached_tnf;bnf=tnf[2];
    if(profile,print("STAGE number_field ",n," ",getwalltime()-p0));
    if(sd==0,sd=splitdata(d,m,lim,num));
    if(profile,print("STAGE splitdata ",n," ",getwalltime()-p0));
    ne=bnfisintnorm(bnf,D,1);nb+=#ne;
    if(#ne>=threshold,nf=ne_filter_crt(n,D,h,ne,sd,m),nf=ne);na+=#nf;
    if(profile && #nf>0,print("KEPT n=",n," D=",D," h=",h," ne=",#ne," keep=",#nf," ms=",getwalltime()-p0));
    if(eval(getenv("COUNTONLY")),next);
    sols=[];
    if(#ne<threshold || #nf>0,
      if(profile,print("THUE_BEGIN ",n," D=",D," ne=",#ne," keep=",#nf," ms=",getwalltime()-p0));
      iferr(sols=thue(tnf,D,expandnorm(nf)),E,
      bad=1;print("THUE_ERROR n=",n," D=",D," ",errname(E)," ",Vec(E))));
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
        print("PARTIAL_OK ",n," D_values=",ds," base=",base," strong=",strong," ne=",nb," after=",na," time=",gettime()),
        print("SEARCH_OK ",n," base=",base," strong=",strong," ne=",nb," after=",na," time=",gettime()))));
};
nlist=eval(getenv("NLIST"));
if(nlist==0,nlist=[eval(getenv("NMIN"))..eval(getenv("NMAX"))]);
for(i=1,#nlist,n=nlist[i];iferr(checkn(n),E,print("N_ERROR ",n," ",errname(E)," ",Vec(E))));
print("CHUNK_FINISHED ",eval(getenv("NMIN"))," ",eval(getenv("NMAX")));
