default(parisizemax,8000000000);
strstr_bytes(vh,vn)={
  my(L=#vh,M=#vn,i);
  for(i=1,L-M+1,if(vh[i..i+M-1]==vn,return(i)));
  return(0);
};
extract_after_key(txt,key)={
  my(v=Vecsmall(txt),vk=Vecsmall(key),pos,j);
  pos=strstr_bytes(v,vk);
  if(pos==0,return(""));
  j=pos+#vk;
  while(j<=#v && v[j]!=34,j++);
  return(Strchr(v[pos+#vk..j-1]));
};
resolve_lib(name,defaultpath,envname)={
  my(ev=getenv(envname),txt);
  if(ev!=0 && ev!="",return(ev));
  txt=iferr(concat(readstr("build/extensions_env.json")),E,"");
  if(txt!="",
    ev=extract_after_key(txt,Str("\"",name,"\": \""));
    if(ev!="",return(ev))
  );
  return(defaultpath);
};
resolve_from_audit(name,defaultpath)={
  my(lines=iferr(readstr("experiments/audit_h1_d1_fullrange.gp"),E,[]),key=Str("./build/",name,"/"),i,line,hit);
  for(i=1,#lines,
    line=lines[i];hit=extract_after_key(line,key);
    if(hit!="",return(concat(key,hit)))
  );
  return(defaultpath);
};
safe_lib=resolve_lib("pari_thue_purecubic_safe","./build/pari_thue_purecubic_safe/57d569ec62705e8f8ccf196e1015b469668ecc451122a8a7709c11ea5007dd9a/libpari_thue_purecubic_safe.so","THUESAFELIB");
fast_lib=resolve_lib("pari_thue_purecubic_fastsolve","./build/pari_thue_purecubic_fastsolve/10af1d06d3c4061eae2c51625f542753bf0e088d96a7aa911910f73d4f9ee1a8/libpari_thue_purecubic_fastsolve.so","THUEFASTLIB");
class_lib=resolve_from_audit("pari_cubic_class_certify_purecubic_v6","./build/pari_cubic_class_certify_purecubic_v6/433fc938f7ef37ac861fabccc3eb9ba0c6aff0e81c0562755af705f2de12cdf5/libpari_cubic_class_certify_purecubic_v6.so");
unit_lib=resolve_from_audit("pari_unit_certify_compact_v5","./build/pari_unit_certify_compact_v5/f02f8131cb4eee435008a84d4a52109ef178346138ec8e53d027a1fb74983a39/libpari_unit_certify_compact_v5.so");
install("pari_thue_safeprec","GDGDG","pari_thue_safeprec",safe_lib);
install("pari_thue_fastsolve","GGGDG","pari_thue_fastsolve",fast_lib);
install("pari_cubic_class_certify_purecubic_v6","iGLL","pari_cubic_class_certify_purecubic_v6",class_lib);
install("pari_unit_certify_compact_v5","iGL","pari_unit_certify_compact_v5",unit_lib);
check_d(d)={
  my(Ds=[1,-1,2,-2,7,8,-8,27,63,100,-100,1000,1234567,-9876543],tnf,a,b);
  tnf=thueinit(x^3-d,1);
  for(j=1,#Ds,
    a=pari_thue_safeprec(tnf,Ds[j],[]);
    b=pari_thue_fastsolve(tnf,Ds[j],[],1);
    if(a!=b,error("MISMATCH ystep=1 d=",d," D=",Ds[j]," a=",a," b=",b))
  );
  return(#Ds);
};
check_step(st)={
  my(tnf=thueinit(x^3-2,1),Ds=vector(40,q,1+2*(q*st)^3),a,b);
  for(j=1,#Ds,
    a=[s|s<-pari_thue_safeprec(tnf,Ds[j],[]),s[2]%st==0];
    b=pari_thue_fastsolve(tnf,Ds[j],[],st);
    if(a!=b,error("MISMATCH ystep=",st," j=",j," a=",a," b=",b))
  );
  return(#Ds);
};
check_certifiers()={
  my(ds=[563730,1200002,2000002,2200202,2200204,2200206,3000002,6000002],b,c1,u1,c2,u2);
  for(i=1,#ds,
    b=bnfinit(x^3-ds[i],1);
    c1=pari_cubic_class_certify_purecubic_v6(b,1,20000);
    u1=pari_unit_certify_compact_v5(b,1);
    c2=pari_cubic_class_certify_purecubic_v6(b,2,20000);
    u2=pari_unit_certify_compact_v5(b,2);
    if(c1!=1||u1!=1||c2!=1||u2!=1,error("CERTIFIER MISMATCH d=",ds[i]," ",[c1,u1,c2,u2]))
  );
  print("CERTIFIER_NOFORK_EQUIV_OK fields=",#ds);
};
check_famat()={
  my(ds=[2,3,5,6,7,10,11,15,19,30,42,251,1009],cnt=0,b,tnf,raw,s1,s2,s3);
  for(i=1,#ds,
    d=ds[i];b=bnfinit(x^3-d,1);tnf=thueinit(x^3-d,1);
    for(y=1,5,
      for(x=1,7,
        D=x^3-d*y^3;if(D==0,next);
        raw=bnfisintnorm(b,D,1);
        s1=thue(tnf,D);
        s2=pari_thue_fastsolve(tnf,D,raw,1);
        s3=pari_thue_safeprec(tnf,D,raw);
        if(s1!=s2||s2!=s3,error("FAMAT_MISMATCH d=",d," D=",D));
        if(!setsearch(Set(s2),[x,y]),error("FAMAT_MISSING_SOLUTION d=",d," D=",D," xy=",[x,y]));
        cnt++
      )
    )
  );
  print("FAMAT_EQUIV_VS_STOCK_OK cases=",cnt);
  return(cnt);
};
regress()={
  my(ds=[2,3,5,6,7,10,11,12,13,15,17,19,30,42],steps=[1,2,3,5,7,100],cnt=0);
  for(i=1,#ds,cnt+=check_d(ds[i]));
  for(k=1,#steps,cnt+=check_step(steps[k]));
  cnt+=check_famat();
  print("REGRESS_ALL_OK cases=",cnt);
  check_certifiers();
};
regress();
quit();
