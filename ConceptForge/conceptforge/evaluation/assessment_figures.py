"""Static figures for the pilot and held-out comparisons."""
from matplotlib import rc_context
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

from evaluation import assessment_dataset as ds
from evaluation.assessment_metrics import TAGS, STAGES, matrix
from evaluation.assessment_prompts import ARMS

INK = "#162e44"
MUTED = "#49647a"
LINE = "#dce5eb"
COLOURS = ("#4466a5", "#0c8073", "#9d5626")
NAMES = ("Basic", "Structured", "Structured + reference")
SCALE = LinearSegmentedColormap.from_list("density", ["#ecf2f6", "#9bcfcc", "#006a66"])


def page(study, count, number, title, caption):
    fig = Figure(figsize=(13, 7.6), facecolor="white")
    fig.text(.055, .935, "CONCEPTFORGE    /    Q-LEARNING", color=COLOURS[1], fontsize=10, weight="bold")
    fig.text(.946, .935, f"{study.upper()}     /     {count} CASES PER STRATEGY     /     {number:02}",
             color=MUTED, fontsize=10, ha="right")
    fig.text(.055, .859, title, color=INK, fontsize=22, weight="bold")
    fig.text(.055, .81, caption, color=MUTED, fontsize=11)
    fig.add_artist(Rectangle((.055,.091), .89,.0013, transform=fig.transFigure, color=LINE))
    return fig


def save(fig, target, note):
    fig.text(.055, .044, note, color=MUTED, fontsize=9.5)
    for ext in ("png","pdf"):
        fig.savefig(target.with_suffix("." + ext), dpi=300, facecolor="white")
    fig.clear()


def bars(fig, x, y, title, values, fmt, maximum=None):
    ax = fig.add_axes([x+.043,y,.305,.18])
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=10, weight="bold")
    scale = maximum or max([v for v in values if v is not None] + [1])
    ax.set_xlim(0, scale*1.28)
    ax.set_ylim(2.5,-.5)
    for i, v in enumerate(values):
        ax.barh(i,scale,height=.42,color="#edf2f6")
        if v is not None:
            ax.barh(i,v,height=.42,color=COLOURS[i])
        ax.text(-.06*scale,i,"ABC"[i],ha="right",va="center",color=COLOURS[i],weight="bold")
        ax.text(1.04*scale,i,fmt(v) if v is not None else "n/a",ha="left",va="center",color=INK,fontsize=10)
    ax.set_axis_off()


def legend(fig):
    for i, x in enumerate((.056,.332,.635)):
        fig.text(x,.744, "ABC"[i] + "    " + NAMES[i], weight="bold", color=COLOURS[i], fontsize=10)


def panel(fig, index, title, values, fmt, maximum=None):
    bars(fig, .055+.47*(index%2), .465-.30*(index//2), title, values, fmt, maximum)


def matrices(folder, study, events, count, stage, number):
    fig = page(study,count,number,("Raw" if stage=="raw" else "Validated") + " predictions by reference label",
               "Rows show the reviewed label. Columns show the predicted label. Each cell gives a case count.")
    rows = [e for e in events if e["status"] != "request_error"]
    for index,arm in enumerate(ARMS):
        x = .113+index*.296
        fig.text(x,.741,arm+"   "+NAMES[index],color=COLOURS[index],fontsize=10.5,weight="bold")
        part = [r for r in rows if r["arm"]==arm]
        for field, categories in enumerate((ds.VERDICTS,TAGS)):
            names = ("Correct","Partial","Wrong","Unsure") if not field else TAGS
            grid = matrix(part,stage,field,categories)
            ax = fig.add_axes([x,.497 if not field else .168,.234,.207 if not field else .239])
            maximum = max(sum(row) for row in grid)
            ax.imshow(grid,cmap=SCALE,vmin=0,vmax=maximum,aspect="auto",interpolation="nearest")
            ax.set_xticks(range(len(names)+1), [*names,"N/A"],fontsize=8)
            ax.set_yticks(range(len(names)), names,fontsize=8.5)
            ax.tick_params(length=0,colors=MUTED,pad=4)
            ax.spines[:].set_visible(False)
            for i,line in enumerate(grid):
                for j,v in enumerate(line):
                    ax.text(j,i,str(v) if v else "·",ha="center",va="center",fontsize=10,
                            weight="bold" if v else "normal",
                            color="white" if v/maximum>.68 else INK if v else "#91a5b3")
    save(fig,folder/(stage+"_confusion"),
         "Upper row = reasoning verdict. Lower row = misconception code. A dot means zero. N/A means no usable prediction at this stage.")


def draw(folder, study, tables, events):
    scores = tables["scores"]
    n = scores[0]["n"]
    def percent(v):
        return f"{100*v:.1f}%"
    with rc_context({"font.family":"DejaVu Sans", "pdf.fonttype":42}):
        f = page(study,n,1,"Agreement with reviewed labels",
                 "Joint agreement requires a match on both the reasoning verdict and the exact misconception label.")
        legend(f)
        for i,(stage,metric,title) in enumerate((
            ("raw","joint","Raw joint agreement"),("validated","joint","Validated joint agreement"),
            ("raw","verdict","Raw verdict agreement"),("raw","tag","Raw misconception label agreement"))):
            values = [r[metric+"_matches"] for r in scores if r["stage"]==stage]
            panel(f,i,title,values,lambda v:f"{v}/{n}   {v/n:.0%}" if n==10 else f"{v}/{n}   {v/n:.1%}",n)
        save(f,folder/"agreement","Each strategy assessed the same cases. Unavailable predictions count as misses. Failed requests are recorded separately.")
        f = page(study,n,2,"Detection of a named misconception",
                 "Raw predictions only. A positive means the response supports a named misconception. NONE is negative.")
        legend(f)
        for i,(k,title) in enumerate((("precision","Precision"),("recall","Recall"),
                                    ("f1","F1 score"),("false_positive_rate","False-positive rate"))):
            panel(f,i,title,[r[k] for r in scores if r["stage"]=="raw"],percent,1)
        support = sum(e["expected"]["misconception_id"]!="NONE" for e in events
                      if e["arm"]=="A" and e["status"]!="request_error")
        save(f,folder/"detection",f"Reference set per strategy: {support} positive and {n-support} negative. Rates use available predictions. Undefined rates appear as n/a.")
        f = page(study,n,3,"Resource use and reliability",
                 "Token use and elapsed time cover returned replies. Each failed request is recorded separately from validation failures.")
        legend(f)
        for i,(k,title,fmt) in enumerate((
            ("tokens","Reported tokens",lambda v:f"{v:,}"),("median_seconds","Median response time",lambda v:f"{v:.2f} s"),
            ("invalid","Replies withheld by validation",str),("request_errors","Failed requests",str))):
            panel(f,i,title,[r[k] for r in tables["resources"]],fmt)
        missing = sum(n-r["token_reports"] for r in tables["resources"])
        save(f,folder/"resources",f"Token counts were missing for {missing} of {3*n} replies. Response time excludes the pause between requests. Each panel uses its own scale.")
        for number, stage in enumerate(STAGES, start=4):
            matrices(folder,study,events,n,stage,number)
