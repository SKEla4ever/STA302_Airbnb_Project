"""Regenerate the common-scale diagnostics and conditional price-power profile."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import linalg

from boxcox_sensitivity import CENTERS, FIELDS, HERE, TABLES, build_design, load_data, transformed_design

OUT = HERE / 'figures'
STYLE = {'reference': ('Reference','#253849','-'), 'predictors_only': ('Predictors only','#098577','--'),
         'response_only': ('Response only','#B65B2F',':'), 'joint': ('Joint','#713B97','-')}


def format_axes(ax):
    ax.spines[['top','right']].set_visible(False)
    ax.tick_params(length=3,color='#aab4bd', labelsize=9)
    ax.grid(axis='y',color='#e4e9ec',linewidth=.6)
    ax.set_axisbelow(True)


def main():
    OUT.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.labelcolor':'#33434e',
                         'axes.titlecolor':'#233740','axes.edgecolor':'#acb8bc'})
    table = pd.read_csv(TABLES/'figure_data.csv')
    fig, axes = plt.subplots(2,3,figsize=(11.8,6.3),sharex='col',sharey='col')
    for row, branch in enumerate(('M130','M139')):
        for case, (title,color,dash) in STYLE.items():
            data = table.loc[(table.branch==branch)&(table.case==case)]
            dec = data.loc[data.display=='fixed_deciles']
            qq = data.loc[data.display=='qq']
            for ax, source, col in zip(axes[row],(dec,dec,qq),('y1','y2','y1')):
                ax.plot(source.x,source[col],color=color,ls=dash,lw=1.7,label=title)
        axes[row,0].axhline(0,color='#888',lw=.7)
        for ax in axes[row]:
            format_axes(ax)
        axes[row,2].plot([-3.8,3.8],[-3.8,3.8],color='#888',ls='--',lw=.8)
        axes[row,0].set_ylabel(branch+'\nMean standardized residual')
        axes[row,1].set_ylabel('SD of standardized residuals')
        axes[row,2].set_ylabel('Observed standardized quantile')
    for ax, title, label in zip(axes[0],('Mean residual by price','Residual spread by price','Normal Q–Q tails'),
                              ('Reference fitted decile','Reference fitted decile','Theoretical normal quantile')):
        ax.set_title(title,loc='left',weight='bold',fontdict={'fontsize':12})
    for ax in axes[1,:2]:
        ax.set_xlabel('Reference fitted decile')
        ax.set_xticks(range(1,11))
    axes[1,2].set_xlabel('Theoretical normal quantile')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,.945),
               ncol=4,frameon=False)
    fig.suptitle('Box–Cox sensitivity across both adjustment models',y=.99,fontsize=17,weight='bold')
    fig.subplots_adjust(top=.80,left=.085,right=.985,bottom=.105,wspace=.32,hspace=.19)
    fig.savefig(OUT/'boxcox_diagnostics.png',dpi=180,facecolor='white')
    plt.close(fig)

    offers = load_data()
    names, base = build_design(offers,'M130')
    powers = pd.read_csv(TABLES/'powers.csv').set_index('case')
    logs = np.log(offers.realSum.to_numpy() / CENTERS[0])
    grid = np.linspace(-.85,.30,116)
    y = np.column_stack([logs if abs(a)<1e-12 else np.expm1(a*logs)/a for a in grid])
    fig, ax = plt.subplots(figsize=(7.4,4.1))
    rows = []
    for case, label, display, color in [('reference','response_only','Reference predictor forms','#1F6669'),
                                        ('joint','joint','Jointly fitted predictor forms','#773F8F')]:
        x,_ = transformed_design(offers,names,base,powers.loc[case])
        q,r = linalg.qr(x,mode='economic',check_finite=False)
        # ||y-Q Q'y||^2 from column norms when Q has orthonormal columns.
        sse = (y*y).sum(axis=0)-((q.T @ y)**2).sum(axis=0)
        nll = .5*(np.log(2*np.pi*sse/len(y))+1)-(grid-1)*logs.mean()+np.log(CENTERS[0])
        fitted_power = powers.loc[label,'response']
        ax.plot(grid,nll,label=display,color=color,lw=2)
        ax.scatter(fitted_power,np.interp(fitted_power,grid,nll),s=36,color=color,zorder=3)
        rows.extend(dict(predictor_powers=case,response_power=a,mean_original_scale_negloglik=v)
                    for a,v in zip(grid,nll))
    ax.axvline(0,ls='--',lw=1,color='#969da1',label='Log price')
    format_axes(ax)
    ax.set(xlabel='Response power',ylabel='Mean negative working log likelihood (EUR scale)')
    ax.set_title('M130 conditional response-power profile',loc='left',fontsize=15,weight='bold')
    ax.legend(frameon=False,fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT/'boxcox_response_profile.png',dpi=185)
    plt.close(fig)
    pd.DataFrame(rows).to_csv(TABLES/'response_profile.csv',index=False)


if __name__ == '__main__':
    main()
