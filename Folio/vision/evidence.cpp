// Training-extract gate. Never print raw OCR or turn uncertainty into zero.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <regex>
#include <sstream>
#include <string>
#include <vector>
using namespace std;
struct Word {
    int x,y,w,h; double score; string text;
    double cy()const{return y+h/2.0;}
};
struct Suggestion { int year,line; long long cents; Word amount; };
void require(bool ok, const char* reason) { if(!ok)throw reason; }
vector<Word> parse() {
    vector<Word> words;
    string s;
    int count=0;
    while (getline(cin,s) && s!="---") {
        require(++count<=512 && s.size()<1024,"length");
        if(s.find("level\t")==0)continue;
        istringstream row(s);
        int level,page,block,p,line,n; Word w;
        require(bool(row>>level>>page>>block>>p>>line>>n>>w.x>>w.y>>w.w>>w.h>>w.score),"invalid-tsv");
        require(page==1,"extra-page");
        if(level!=5)continue;
        require(bool(row>>w.text),"token");
        require(w.x>=0 && w.y>=0 && w.h>0 && w.w>0 && w.x<20000 && w.y<20000 && w.w<20000 && w.h<20000,"geometry");
        words.push_back(w);
    }
    return words;
}
Suggestion extract(vector<Word> words) {
    // PSM 11 may separate numeric cells from line labels. Rebuild rows by y-center.
    sort(words.begin(),words.end(),[](auto&a,auto&b){return a.cy()<b.cy();});
    vector<vector<Word>> rows;
    for(auto &w:words){
        if(rows.empty() || w.cy()-rows.back().front().cy()>0.86*max(w.h,rows.back().front().h))
            rows.emplace_back();
        rows.back().push_back(w);
    }
    int year=0,revision=0,form=0,section=0,synthetic=0,candidates=0,line=0;
    Word amount{};
    for(auto &r:rows){
        sort(r.begin(),r.end(),[](auto&a,auto&b){return a.x<b.x;});
        string row;
        for(auto&w:r)row+=w.text+" ";
        if(row.find("Form ")!=string::npos){
            require(row.find("Form 6765 ")==0 && ++form==1,"form");
            if(row.find("SYNTHETIC EXTRACT ")!=string::npos)++synthetic;
        }
        if(row.find("Section ")!=string::npos)
            require(row.find("Section B ")==0 && ++section==1,"section");
        for(size_t i=0;i<r.size();++i){
            if(r[i].text=="Tax"){
                require(!year && i+2<r.size() && r[i+1].text=="year" && regex_match(r[i+2].text,regex("202[2-5]")) && r[i+2].score>=75,"tax-year");
                year=stoi(r[i+2].text);
            }
            if(r[i].text=="Rev."){
                require(!revision && i+1<r.size() && regex_match(r[i+1].text,regex("202[034]")),"revision");
                revision=stoi(r[i+1].text);
            }
        }
        if(row.find("qualified")!=string::npos || row.find("expenses")!=string::npos || row.find("Total")!=string::npos){
            require(++candidates==1 && r.size()==6,"ambiguous-or-empty");
            require(r[1].text=="Total" && r[2].text=="qualified" && r[3].text=="research" && r[4].text=="expenses","label");
            require(r[0].text=="20" || r[0].text=="28","line");
            line=stoi(r[0].text);
            amount=r[5];
            require(amount.score>=80 && r[0].score>=65,"confidence");
        }
    }
    require(form==1 && section==1 && synthetic==1 && candidates==1 && year,"missing-evidence");
    require(revision==(year==2022?2020:min(year,2024)) && line==(revision<2024?28:20),"revision-line");
    string s=amount.text;
    require(regex_match(s,regex(R"(\$(0|[1-9][0-9]{0,2}(,[0-9]{3}){0,3})\.[0-9]{2})")),"amount-format");
    s.erase(remove_if(s.begin(),s.end(),[](char c){return c==','||c=='$'||c=='.';}),s.end());
    return {year,line,stoll(s),amount};
}
int main(){
    try{
        auto a=extract(parse()), b=extract(parse());
        require(a.year==b.year && a.line==b.line && a.cents==b.cents,"disagreement");
        auto u=a.amount,v=b.amount;
        int dx=max(0,min(u.x+u.w,v.x+v.w)-max(u.x,v.x));
        int dy=max(0,min(u.y+u.h,v.y+v.h)-max(u.y,v.y));
        double intersection=double(dx)*dy;
        require(intersection/(u.w*u.h+v.w*v.h-intersection)>=0.75,"box-disagreement");
        cout<<R"({"status":"review","confirmed":false,"year":)"<<a.year<<",\"line\":"<<a.line<<",\"qre_cents\":"<<a.cents
            <<",\"box\":["<<u.x<<","<<u.y<<","<<u.w<<","<<u.h<<"],\"min_amount_score\":"<<min(u.score,v.score)<<"}\n";
        return 0;
    } catch(const char* why) {
        cout<<R"({"status":"hold","reason":")"<<why<<"\"}\n";
        return 2;
    }
}
