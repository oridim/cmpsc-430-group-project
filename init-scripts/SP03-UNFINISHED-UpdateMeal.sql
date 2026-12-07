create or replace procedure UpdateMeal (
pID                in number,
pname              in varchar2,
pglutenFree        in BOOLEAN,
pvegan             in BOOLEAN,
pcarbohydratesGram in number,
plipidsGram        in number,
pproteinsGram      in number

) as
begin


update Meal 
set 
                name   = pname           ,
                glutenFree   =  pglutenFree    ,
                vegan    =   pvegan      ,
                carbohydratesGram  = pcarbohydratesGram,
                lipidsGram  =   plipidsGram   ,
                proteinsGram  =  pproteinsGram  
                    
            where id = pID;

end;
/