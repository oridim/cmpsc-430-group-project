create or replace procedure insertmeal (
   pid                in number,
   pname              in varchar2,
   pglutenfree        in number, --The app takes these as 1 or 0 not boolean
   pvegan             in number, --The app takes these as 1 or 0 not boolean
   pcarbohydratesgram in number,
   plipidsgram        in number,
   pproteinsgram      in number
) as
begin
   insert into meal (
      id,
      name,
      glutenfree,
      vegan,
      carbohydratesgram,
      lipidsgram,
      proteinsgram
   ) values
      ( meal_seq.nextval, --Haven't had to use this before. Prob could have done it some other way on the front end but idk
        pname,
        pglutenfree,
        pvegan,
        pcarbohydratesgram,
        plipidsgram,
        pproteinsgram );

end;
/