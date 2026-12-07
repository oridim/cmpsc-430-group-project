create or replace procedure InsertMeal (
pname              in varchar2,
pglutenFree        in BOOLEAN,
pvegan             in BOOLEAN,
pcarbohydratesGram in number,
plipidsGram        in number,
pproteinsGram      in number

) as
begin


insert into Meal (id              ,
                name              ,
                glutenFree        ,
                vegan             ,
                carbohydratesGram ,
                lipidsGram        ,
                proteinsGram      
                  )
                values (
                pname             ,
                pglutenFree       ,
                pvegan            ,
                pcarbohydratesGram,
                plipidsGram       ,
                pproteinsGram     

                    
                );

end;
/