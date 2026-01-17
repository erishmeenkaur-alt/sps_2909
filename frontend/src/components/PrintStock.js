import React from 'react';
import { Building2 } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

export const PrintStock = ({ inventory, warehouse }) => {
  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="print-container">
      <style>{`
        @media print {
          body * {
            visibility: hidden;
          }
          .print-container, .print-container * {
            visibility: visible;
          }
          .print-container {
            position: absolute;
            left: 0;
            top: 0;
            width: 100%;
          }
          .no-print {
            display: none;
          }
          @page {
            margin: 0.5in;
          }
        }
      `}</style>

      <button 
        onClick={handlePrint}
        className="no-print mb-4 px-4 py-2 bg-lime-700 text-white rounded-md hover:bg-lime-800"
      >
        Print Stock Report
      </button>

      <div className="bg-white p-8" style={{ fontFamily: 'Arial, sans-serif' }}>
        {/* Letterhead */}
        <div className="border-b-2 border-lime-700 pb-4 mb-6">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-3xl font-bold text-lime-800" style={{ fontFamily: 'Georgia, serif' }}>
                S.P SINGH AND SONS
              </h1>
              <p className="text-xs text-stone-600 mt-1">
                Regd Office: 1158, Kanak Mandi Near Golden Temple<br />
                Amritsar (Punjab) India 143001
              </p>
            </div>
            <div className="text-right">
              <img src="/logo.jpeg" alt="SPS Groups" className="h-16 mb-2" />
              <p className="text-xs font-semibold text-lime-800">SPS GROUPS</p>
            </div>
          </div>
          <div className="flex justify-between mt-3 text-xs text-stone-600">
            <div>
              <p><strong>Tel:</strong> +91 9815269088, +91 9463564199</p>
              <p><strong>Email:</strong> spsinghandsons@gmail.com</p>
            </div>
            <div className="text-right">
              <p><strong>Website:</strong> www.amanbrand.in</p>
              <p><strong>GSTIN:</strong> 03AOIPS7062J1ZN</p>
            </div>
          </div>
        </div>

        {/* Report Header */}
        <div className="text-center mb-6">
          <h2 className="text-2xl font-bold text-stone-800 mb-2">STOCK INVENTORY REPORT</h2>
          <div className="flex justify-center items-center gap-3 text-sm text-stone-600">
            <div className="flex items-center gap-1">
              <Building2 className="w-4 h-4" />
              <span><strong>Warehouse:</strong> {warehouse}</span>
            </div>
            <span>•</span>
            <span><strong>Date:</strong> {new Date().toLocaleDateString('en-IN')}</span>
          </div>
        </div>

        {/* Stock Table */}
        <table className="w-full border-collapse" style={{ fontSize: '11px' }}>
          <thead>
            <tr style={{ backgroundColor: '#f5f5f4', borderBottom: '2px solid #78716c' }}>
              <th className="text-left p-2 border border-stone-300">S.No</th>
              <th className="text-left p-2 border border-stone-300">Product Name</th>
              <th className="text-left p-2 border border-stone-300">Category</th>
              <th className="text-left p-2 border border-stone-300">Vendor</th>
              <th className="text-right p-2 border border-stone-300">In Stock (kg)</th>
              <th className="text-right p-2 border border-stone-300">Out Stock (kg)</th>
              <th className="text-right p-2 border border-stone-300">Current Stock (kg)</th>
              <th className="text-center p-2 border border-stone-300">Status</th>
            </tr>
          </thead>
          <tbody>
            {inventory.length === 0 ? (
              <tr>
                <td colSpan={8} className="text-center p-4 text-stone-500">
                  No inventory data available
                </td>
              </tr>
            ) : (
              inventory.map((item, index) => {
                let status = "Healthy";
                if (item.current_stock === 0) {
                  status = "Out of Stock";
                } else if (item.current_stock < 500) {
                  status = "Low Stock";
                }

                return (
                  <tr key={item.id} style={{ borderBottom: '1px solid #e7e5e4' }}>
                    <td className="p-2 border border-stone-300">{index + 1}</td>
                    <td className="p-2 border border-stone-300 font-medium">{item.product_name}</td>
                    <td className="p-2 border border-stone-300">{item.category}</td>
                    <td className="p-2 border border-stone-300">{item.vendor}</td>
                    <td className="p-2 border border-stone-300 text-right">{item.in_stock.toFixed(2)}</td>
                    <td className="p-2 border border-stone-300 text-right">{item.out_stock.toFixed(2)}</td>
                    <td className="p-2 border border-stone-300 text-right font-semibold">{item.current_stock.toFixed(2)}</td>
                    <td className="p-2 border border-stone-300 text-center">
                      <span style={{
                        padding: '2px 6px',
                        borderRadius: '4px',
                        fontSize: '10px',
                        fontWeight: 'bold',
                        backgroundColor: status === 'Out of Stock' ? '#fee2e2' : status === 'Low Stock' ? '#fef3c7' : '#dcfce7',
                        color: status === 'Out of Stock' ? '#991b1b' : status === 'Low Stock' ? '#92400e' : '#166534'
                      }}>
                        {status}
                      </span>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
          <tfoot>
            <tr style={{ backgroundColor: '#f5f5f4', fontWeight: 'bold', borderTop: '2px solid #78716c' }}>
              <td colSpan={6} className="p-2 border border-stone-300 text-right">Total Current Stock:</td>
              <td className="p-2 border border-stone-300 text-right">
                {inventory.reduce((sum, item) => sum + item.current_stock, 0).toFixed(2)} kg
              </td>
              <td className="p-2 border border-stone-300"></td>
            </tr>
          </tfoot>
        </table>

        {/* Footer */}
        <div className="mt-8 pt-4 border-t border-stone-300">
          <div className="flex justify-between text-xs text-stone-600">
            <div>
              <p><strong>Prepared By:</strong> _______________</p>
              <p className="mt-4"><strong>Signature:</strong> _______________</p>
            </div>
            <div className="text-right">
              <p><strong>Authorized By:</strong> _______________</p>
              <p className="mt-4"><strong>Signature:</strong> _______________</p>
            </div>
          </div>
          <p className="text-center text-xs text-stone-500 mt-6">
            This is a computer-generated report from SPS Groups Inventory Management System
          </p>
        </div>
      </div>
    </div>
  );
};

export default PrintStock;