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
possiblem(D,h,n,m)={
  my(q3,cubes,target,p,q);
  cubes=vector(m,p,(p-1)^3%m);
  for(q=0,m-1,
    if(gcd(q,gcd(m,D))>1,next);
    if(!issquare(Mod(q*h,m)),next);
    q3=q^3%m;
    target=(n*q3+D)%m;
    for(p=1,m,if(cubes[p]==target,return(1)));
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
inverted_cache_c=[];inverted_cache_tnf=[];
inverted_field(C)={
  for(j=1,#inverted_cache_c,if(inverted_cache_c[j]==C,return(inverted_cache_tnf[j])));
  inverted_cache_c=concat(inverted_cache_c,[C]);
  inverted_cache_tnf=concat(inverted_cache_tnf,[thueinit(x^3-C,1)]);
  return(inverted_cache_tnf[#inverted_cache_tnf]);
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
cached_d=0;cached_tnf=0;
checkn(n)={
  my(A,fa,tnf,ds,D,h,ok,sols,bad=0,p,q,g,X,k,y,curmods,base=0,strong=0,nb=0,na=0,ni=0,sd=0,ne,nf,threshold,num,profile,p0,d,m,fn,e,lim,cubelim,idata,itnf,iok);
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
    h=A/D;ok=1;
    for(j=1,#curmods,if(!possiblem(D,h,n,curmods[j]),ok=0;break));
    if(!ok,next);
    base++;
    if(!stronglocal(D,h,n,fa),next);
    strong++;
    sols=[];iok=0;idata=[];
    if(!eval(getenv("COUNTONLY")) && !eval(getenv("NOINVERT")),idata=inverted_data(n,D));
    if(#idata,
      iferr(
        itnf=inverted_field(idata[3]);
        sols=inverted_solutions(n,D,idata[1],idata[2],idata[4],m,itnf);iok=1,
      E,bad=1;print("THUE_ERROR n=",n," D=",D," inverted ",errname(E)," ",Vec(E)));
      if(iok,ni++),
      if(d!=cached_d,cached_tnf=thueinit(x^3-d,1);cached_d=d);
      tnf=cached_tnf;bnf=tnf[2];
      if(profile,print("STAGE number_field ",n," ",getwalltime()-p0));
      if(sd==0,sd=splitdata(d,m,lim,num));
      if(profile,print("STAGE splitdata ",n," ",getwalltime()-p0));
      ne=bnfisintnorm(bnf,D,1);nb+=#ne;
      if(#ne>=threshold,nf=ne_filter_crt(n,D,h,ne,sd,m),nf=ne);na+=#nf;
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
